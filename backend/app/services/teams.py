from uuid import UUID

from app.core.errors import AppError, ConflictError, ForbiddenError, NotFoundError
from app.domain.checkins import TRIAL, WEEK, current_week, is_on_trial, is_quiet
from app.domain.setup import STEPS, commit_id, repo_name
from app.models import CheckIn, Membership, Message, Project, ProjectLink, Task, User
from app.models.project import CLOSED, FINISHED, OPEN, REVIEW
from app.repositories.unit_of_work import UnitOfWork
from app.schemas.project import (
    CheckInCreate,
    CheckInResponse,
    LinkCreate,
    LinkResponse,
    MemberResponse,
    MessageCreate,
    MessageResponse,
    ReviewResponse,
    TaskFinish,
    TaskInput,
    TaskSendBack,
    TeamCard,
    Workspace,
)
from app.services.activity import ActivityService
from app.services.checks import Checks
from app.services.clock import Clock
from app.services.presenter import (
    Presenter,
    person,
    requirement_responses,
    step_responses,
    task_response,
)

MAX_TASKS, MAX_LINKS = 200, 20


class TeamService:
    """Everything inside a team space. Only members get past `_team`."""

    def __init__(self, uow: UnitOfWork, checks: Checks, clock: Clock) -> None:
        self._uow = uow
        self._checks = checks
        self._clock = clock
        self._activity = ActivityService(uow, checks, clock)

    # Reading

    def mine(self, user: User) -> list[TeamCard]:
        cards = []
        for project in self._uow.projects.of_member(user.id):
            me = project.membership_of(user.id)
            if me:
                cards.append(
                    TeamCard(
                        id=project.id,
                        title=project.title,
                        status=project.status,
                        role=me.role.name,
                        team=[person(m.user) for m in project.members],
                        needs_check_in=self._needs_check_in(project, me),
                    )
                )
        return cards

    def workspace(self, user: User, project_id: UUID) -> Workspace:
        project, me = self.require_team(user, project_id, status=(OPEN, REVIEW, FINISHED))
        now = self._clock.now()
        shared = set(range(7)).intersection(*(m.user.days for m in project.members))
        return Workspace(
            project=Presenter(self._uow, user).card(project),
            is_owner=project.owner_id == user.id,
            week=min(project.weeks, (now - project.created_at) // WEEK + 1),
            shared_days=sorted(shared),
            can_leave_freely=self._can_leave_freely(project, me),
            requirements=requirement_responses(project),
            setup=step_responses(project),
            activity=self._activity.summary(project),
            submit_problem=self.submit_problem(project) if project.status == OPEN else "",
            review=self._review(project),
            members=[self._member(project, member, user) for member in project.members],
            tasks=[task_response(project, t) for t in self._uow.workspace.tasks(project.id)],
            messages=[
                MessageResponse(
                    id=m.id, person=person(m.user), text=m.text, created_at=m.created_at
                )
                for m in self._uow.workspace.messages(project.id)
            ],
            links=[LinkResponse.model_validate(x) for x in self._uow.workspace.links(project.id)],
        )

    def _review(self, project: Project) -> ReviewResponse | None:
        review = self._uow.reviews.latest(project.id)
        if review is None:
            return None
        return ReviewResponse(
            id=review.id,
            reviewer=person(review.reviewer) if review.reviewer else None,
            submitted_at=review.submitted_at,
            decided_at=review.decided_at,
            is_approved=review.is_approved,
            feedback=review.feedback,
        )

    def submit_problem(self, project: Project) -> str:
        """What is left before the project can be handed in, or an empty string."""
        if not project.builders:
            return "Nobody has joined the team yet."
        done = {step.key for step in project.steps}
        if left := [step.name for step in STEPS if step.key not in done]:
            return f"Finish the setup first: {left[0]}."
        tasks = self._uow.workspace.tasks(project.id)
        if not tasks:
            return "There are no tasks yet. The mentor adds them."
        if left_tasks := sum(task.stage != "done" for task in tasks):
            return f"{left_tasks} of {len(tasks)} tasks aren’t finished."
        return ""

    def refresh_activity(self, user: User, project_id: UUID) -> None:
        project, _ = self.require_team(user, project_id, status=(OPEN, REVIEW, FINISHED))
        if project.status == OPEN:
            self._activity.refresh(project)

    def _member(self, project: Project, member: Membership, viewer: User) -> MemberResponse:
        is_owner = member.user_id == project.owner_id
        on_trial = not is_owner and is_on_trial(member.joined_at, self._clock.now())
        last = member.check_ins[-1] if member.check_ins else None
        return MemberResponse(
            id=member.id,
            person=person(member.user),
            role=member.role.name,
            is_owner=is_owner,
            is_me=member.user_id == viewer.id,
            joined_at=member.joined_at,
            trial_ends_at=member.joined_at + TRIAL if on_trial else None,
            is_quiet=project.status == OPEN and self._is_quiet(member),
            needs_check_in=self._needs_check_in(project, member),
            last_check_in=CheckInResponse.model_validate(last) if last else None,
            credit=member.credit,
            confirmed_by=[person(c.user) for c in member.confirmations],
        )

    def _weeks_done(self, member: Membership) -> set[int]:
        return {check_in.week for check_in in member.check_ins}

    def _is_quiet(self, member: Membership) -> bool:
        return is_quiet(member.joined_at, self._clock.now(), self._weeks_done(member))

    def _needs_check_in(self, project: Project, member: Membership) -> bool:
        week = current_week(member.joined_at, self._clock.now())
        return project.status == OPEN and week not in self._weeks_done(member)

    # Working

    def check_in(self, user: User, project_id: UUID, report: CheckInCreate) -> None:
        _, me = self.require_team(user, project_id)
        now = self._clock.now()
        week = current_week(me.joined_at, now)
        if week in self._weeks_done(me):
            raise ConflictError("You already sent this week’s update.")
        me.check_ins.append(CheckIn(week=week, created_at=now, **report.model_dump()))
        self._uow.flush(otherwise="You already sent this week’s update.")
        self._uow.commit()

    # Tasks: the mentor writes them, the team picks them up and finishes them with a commit.

    def add_task(self, mentor: User, project_id: UUID, wanted: TaskInput) -> None:
        project = self._mentored(mentor, project_id)
        if len(self._uow.workspace.tasks(project.id)) >= MAX_TASKS:
            raise AppError("That’s a lot of tasks. Remove some before you add more.")
        self._require_fits(project, wanted)
        self._uow.workspace.add(
            Task(project_id=project.id, created_at=self._clock.now(), **wanted.model_dump())
        )
        self._tell_assignee(project, wanted)
        self._uow.commit()

    def change_task(self, mentor: User, project_id: UUID, task_id: UUID, wanted: TaskInput) -> None:
        project = self._mentored(mentor, project_id)
        task = self._task(project, task_id)
        if task.stage == "done":
            raise ConflictError("That task is finished. Send it back before you change it.")
        self._require_fits(project, wanted)
        if task.assignee_id != wanted.assignee_id:
            task.stage = "todo"
            self._tell_assignee(project, wanted)
        for name, value in wanted.model_dump().items():
            setattr(task, name, value)
        self._uow.commit()

    def remove_task(self, mentor: User, project_id: UUID, task_id: UUID) -> None:
        project = self._mentored(mentor, project_id)
        self._uow.workspace.delete(self._task(project, task_id))
        self._uow.commit()

    def pick_up_task(self, user: User, project_id: UUID, task_id: UUID) -> None:
        project = self._building(user, project_id)
        task = self._task(project, task_id)
        if task.stage == "done" or task.assignee_id not in (None, user.id):
            raise ConflictError("A teammate already has that task.")
        task.assignee_id, task.stage = user.id, "doing"
        self._uow.commit()

    def put_back_task(self, user: User, project_id: UUID, task_id: UUID) -> None:
        project = self._building(user, project_id)
        task = self._my_task(project, task_id, user)
        task.assignee_id, task.stage = None, "todo"
        self._uow.commit()

    def finish_task(self, user: User, project_id: UUID, task_id: UUID, wanted: TaskFinish) -> None:
        project = self._building(user, project_id)
        task = self._my_task(project, task_id, user)
        name = repo_name(project.repo_url)
        if not name:
            raise AppError("Connect the team’s GitHub repository in the setup first.")
        sha = commit_id(wanted.commit, name)
        if not sha:
            raise AppError("Paste a commit ID, or a link to a commit in your team’s repository.")
        repo = self._checks.repo(name)
        commit = self._checks.commit(repo, sha) if repo else None
        if commit is None:
            raise AppError(
                "That commit isn’t on your main branch. Push it and merge your pull request first."
            )
        for other in self._uow.workspace.tasks(project.id):
            if other.commit_sha == commit.sha:
                raise ConflictError(f"That commit already finishes “{other.title}”.")
        task.commit_sha, task.commit_author = commit.sha, commit.author
        task.stage, task.sent_back = "done", ""
        self._uow.commit()

    def send_back_task(
        self, mentor: User, project_id: UUID, task_id: UUID, wanted: TaskSendBack
    ) -> None:
        project = self._mentored(mentor, project_id)
        task = self._task(project, task_id)
        if task.stage != "done":
            raise ConflictError("That task isn’t finished yet.")
        still_here = task.assignee_id and project.membership_of(task.assignee_id)
        task.stage = "doing" if still_here else "todo"
        task.commit_sha = task.commit_author = ""
        task.sent_back = wanted.note
        if still_here and task.assignee_id:
            news = f"{mentor.name} sent back “{task.title}” on {project.title}."
            self._tell(task.assignee_id, news[:300], project)
        else:
            task.assignee_id = None
        self._uow.commit()

    @staticmethod
    def _require_fits(project: Project, wanted: TaskInput) -> None:
        if wanted.week > project.weeks:
            raise AppError(f"This project has {project.weeks} weeks.")
        if wanted.assignee_id and all(m.user_id != wanted.assignee_id for m in project.builders):
            raise AppError("That person isn’t building on this team.")

    def _tell_assignee(self, project: Project, wanted: TaskInput) -> None:
        if wanted.assignee_id:
            news = f"You have a new task on {project.title}: {wanted.title}"
            self._tell(wanted.assignee_id, news[:300], project)

    def _mentored(self, mentor: User, project_id: UUID) -> Project:
        project, _ = self.require_team(mentor, project_id)
        if project.owner_id != mentor.id:
            raise ForbiddenError("Only the mentor writes the tasks.")
        return project

    def _building(self, user: User, project_id: UUID) -> Project:
        """The project, locked so two people can't pick up the same task."""
        self.require_team(user, project_id)
        project = self._uow.projects.get(project_id, for_update=True)
        if project is None or project.status != OPEN:
            raise ConflictError("This project just changed. Load the page again.")
        if project.owner_id == user.id:
            raise ForbiddenError("Tasks are for the team. You’re the mentor.")
        return project

    def _my_task(self, project: Project, task_id: UUID, user: User) -> Task:
        task = self._task(project, task_id)
        if task.assignee_id != user.id or task.stage != "doing":
            raise ConflictError("Pick up the task first.")
        return task

    def _task(self, project: Project, task_id: UUID) -> Task:
        task = self._uow.workspace.task(project.id, task_id)
        if task is None:
            raise NotFoundError("That task was removed.")
        return task

    def send_message(self, user: User, project_id: UUID, message: MessageCreate) -> None:
        project, _ = self.require_team(user, project_id, status=(OPEN, REVIEW, FINISHED))
        self._uow.workspace.add(
            Message(
                project_id=project.id,
                user_id=user.id,
                text=message.text,
                created_at=self._clock.now(),
            )
        )
        self._uow.commit()

    def add_link(self, user: User, project_id: UUID, link: LinkCreate) -> None:
        project, _ = self.require_team(user, project_id)
        if len(self._uow.workspace.links(project.id)) >= MAX_LINKS:
            raise AppError("Remove a link before you add another.")
        self._uow.workspace.add(
            ProjectLink(
                project_id=project.id,
                label=link.label,
                url=link.url,
                created_at=self._clock.now(),
            )
        )
        self._uow.flush(otherwise="That link is already here.")
        self._uow.commit()

    def remove_link(self, user: User, project_id: UUID, link_id: UUID) -> None:
        project, _ = self.require_team(user, project_id)
        link = self._uow.workspace.link(project.id, link_id)
        if link is None:
            raise NotFoundError("Somebody already removed that link.")
        self._uow.workspace.delete(link)
        self._uow.commit()

    # Leaving

    def _can_leave_freely(self, project: Project, me: Membership) -> bool:
        """Free during the trial, and when the owner has gone quiet: that isn't your fault."""
        owner = project.membership_of(project.owner_id)
        return is_on_trial(me.joined_at, self._clock.now()) or (
            owner is not None and self._is_quiet(owner)
        )

    def leave(self, user: User, project_id: UUID) -> None:
        project, me = self.require_team(user, project_id)
        if project.owner_id == user.id:
            raise AppError("You started this project, so close it instead of leaving.")
        now = self._clock.now()
        me.left_midway = not self._can_leave_freely(project, me)
        me.left_at = now
        self._uow.workspace.drop_tasks_of(project.id, user.id)
        self._tell(project.owner_id, f"{user.name} left {project.title}.", project)
        self._uow.commit()

    def reopen_role(self, owner: User, project_id: UUID, membership_id: UUID) -> None:
        """Take somebody off the team: during their trial, or once they have gone quiet."""
        project, _ = self.require_team(owner, project_id)
        if project.owner_id != owner.id:
            raise ForbiddenError("Only the person who started the project can do that.")
        member = next((m for m in project.members if m.id == membership_id), None)
        if member is None or member.user_id == owner.id:
            raise NotFoundError("That person isn’t on the team.")
        now = self._clock.now()
        on_trial = is_on_trial(member.joined_at, now)
        if not on_trial and not self._is_quiet(member):
            raise AppError(
                "After the trial, a role can reopen only when someone misses two weekly updates."
            )
        member.left_at = now
        self._uow.workspace.drop_tasks_of(project.id, member.user_id)
        member.left_midway = not on_trial
        reason = (
            "The team ended your trial"
            if on_trial
            else "Your role was reopened after two missed weekly updates"
        )
        self._uow.notifications.add(
            user_id=member.user_id, text=f"{reason} on {project.title}.", path="/feed", now=now
        )
        self._uow.commit()

    # Finishing

    def write_credit(self, user: User, project_id: UUID, credit: str) -> None:
        project, me = self.require_team(user, project_id, status=(FINISHED,))
        if project.owner_id == user.id:
            raise ForbiddenError("This part is for the people who built it.")
        if credit != me.credit:
            me.credit = credit
            me.confirmations.clear()  # teammates confirmed the old words, not these
        self._uow.commit()

    def confirm_credit(self, user: User, project_id: UUID, membership_id: UUID) -> None:
        project, me = self.require_team(user, project_id, status=(FINISHED,))
        member = next((m for m in project.members if m.id == membership_id), None)
        if member is None or member.id == me.id:
            raise AppError("Only a teammate can confirm that.")
        if not member.credit:
            raise AppError(f"{member.user.name} hasn’t written what they did yet.")
        is_first = not member.confirmations
        self._uow.projects.confirm_credit(member.id, user.id)
        if is_first:
            self._uow.notifications.add(
                user_id=member.user_id,
                text=f"{user.name} confirmed your work on {project.title}. It’s on your profile.",
                path=f"/people/{member.user_id}",
                now=self._clock.now(),
            )
        self._uow.commit()

    def _tell(self, user_id: UUID, text: str, project: Project) -> None:
        self._uow.notifications.add(
            user_id=user_id, text=text, path=f"/team/{project.id}", now=self._clock.now()
        )

    def require_team(
        self, user: User, project_id: UUID, status: tuple[str, ...] = (OPEN,)
    ) -> tuple[Project, Membership]:
        project = self._uow.projects.get(project_id)
        me = project.membership_of(user.id) if project else None
        # The same answer whether it doesn't exist or isn't theirs.
        if project is None or me is None or project.status == CLOSED:
            raise NotFoundError("You’re not on that team.")
        if project.status not in status:
            raise ConflictError(
                {
                    OPEN: "This project isn’t finished yet.",
                    REVIEW: "The project is being reviewed, so nothing can change right now.",
                    FINISHED: "This project is finished.",
                }[project.status]
            )
        return project, me
