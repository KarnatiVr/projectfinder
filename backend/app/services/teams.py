from uuid import UUID

from app.core.errors import AppError, ConflictError, ForbiddenError, NotFoundError
from app.domain.checkins import TRIAL, WEEK, current_week, is_on_trial, is_quiet
from app.models import CheckIn, Membership, Message, Project, ProjectLink, Task, User
from app.models.project import CLOSED, FINISHED, OPEN
from app.repositories.unit_of_work import UnitOfWork
from app.schemas.project import (
    CheckInCreate,
    CheckInResponse,
    LinkCreate,
    LinkResponse,
    MemberResponse,
    MessageCreate,
    MessageResponse,
    TaskCreate,
    TaskResponse,
    TaskUpdate,
    TeamCard,
    Workspace,
)
from app.services.clock import Clock
from app.services.presenter import Presenter, person

MAX_TASKS, MAX_LINKS = 200, 20


class TeamService:
    """Everything inside a team space. Only members get past `_team`."""

    def __init__(self, uow: UnitOfWork, clock: Clock) -> None:
        self._uow = uow
        self._clock = clock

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
        project, me = self._team(user, project_id, status=(OPEN, FINISHED))
        now = self._clock.now()
        shared = set(range(7)).intersection(*(m.user.days for m in project.members))
        return Workspace(
            project=Presenter(self._uow, user).card(project),
            is_owner=project.owner_id == user.id,
            week=min(project.weeks, (now - project.created_at) // WEEK + 1),
            shared_days=sorted(shared),
            can_leave_freely=self._can_leave_freely(project, me),
            members=[self._member(project, member, user) for member in project.members],
            tasks=[TaskResponse.model_validate(t) for t in self._uow.workspace.tasks(project.id)],
            messages=[
                MessageResponse(
                    id=m.id, person=person(m.user), text=m.text, created_at=m.created_at
                )
                for m in self._uow.workspace.messages(project.id)
            ],
            links=[LinkResponse.model_validate(x) for x in self._uow.workspace.links(project.id)],
        )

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
        _, me = self._team(user, project_id)
        now = self._clock.now()
        week = current_week(me.joined_at, now)
        if week in self._weeks_done(me):
            raise ConflictError("You already sent this week’s update.")
        me.check_ins.append(CheckIn(week=week, created_at=now, **report.model_dump()))
        self._uow.flush(otherwise="You already sent this week’s update.")
        self._uow.commit()

    def add_task(self, user: User, project_id: UUID, wanted: TaskCreate) -> None:
        project, _ = self._team(user, project_id)
        if len(self._uow.workspace.tasks(project.id)) >= MAX_TASKS:
            raise AppError("That’s a lot of tasks. Remove some before you add more.")
        if wanted.week > project.weeks:
            raise AppError(f"This project has {project.weeks} weeks.")
        if wanted.assignee_id and not project.membership_of(wanted.assignee_id):
            raise AppError("That person isn’t on the team.")
        self._uow.workspace.add(
            Task(
                project_id=project.id,
                title=wanted.title,
                week=wanted.week,
                stage="todo",
                assignee_id=wanted.assignee_id,
                created_at=self._clock.now(),
            )
        )
        self._uow.commit()

    def change_task(self, user: User, project_id: UUID, task_id: UUID, changes: TaskUpdate) -> None:
        project, _ = self._team(user, project_id)
        task = self._task(project, task_id)
        if changes.stage:
            task.stage = changes.stage
        if changes.week:
            task.week = min(changes.week, project.weeks)
        self._uow.commit()

    def remove_task(self, user: User, project_id: UUID, task_id: UUID) -> None:
        project, _ = self._team(user, project_id)
        self._uow.workspace.delete(self._task(project, task_id))
        self._uow.commit()

    def _task(self, project: Project, task_id: UUID) -> Task:
        task = self._uow.workspace.task(project.id, task_id)
        if task is None:
            raise NotFoundError("Somebody already removed that task.")
        return task

    def send_message(self, user: User, project_id: UUID, message: MessageCreate) -> None:
        project, _ = self._team(user, project_id, status=(OPEN, FINISHED))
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
        project, _ = self._team(user, project_id)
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
        project, _ = self._team(user, project_id)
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
        project, me = self._team(user, project_id)
        if project.owner_id == user.id:
            raise AppError("You started this project, so close it instead of leaving.")
        now = self._clock.now()
        me.left_midway = not self._can_leave_freely(project, me)
        me.left_at = now
        self._tell(project.owner_id, f"{user.name} left {project.title}.", project)
        self._uow.commit()

    def reopen_role(self, owner: User, project_id: UUID, membership_id: UUID) -> None:
        """Take somebody off the team: during their trial, or once they have gone quiet."""
        project, _ = self._team(owner, project_id)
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
        _, me = self._team(user, project_id, status=(FINISHED,))
        if credit != me.credit:
            me.credit = credit
            me.confirmations.clear()  # teammates confirmed the old words, not these
        self._uow.commit()

    def confirm_credit(self, user: User, project_id: UUID, membership_id: UUID) -> None:
        project, me = self._team(user, project_id, status=(FINISHED,))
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

    def _team(
        self, user: User, project_id: UUID, status: tuple[str, ...] = (OPEN,)
    ) -> tuple[Project, Membership]:
        project = self._uow.projects.get(project_id)
        me = project.membership_of(user.id) if project else None
        # The same answer whether it doesn't exist or isn't theirs.
        if project is None or me is None or project.status == CLOSED:
            raise NotFoundError("You’re not on that team.")
        if project.status not in status:
            raise ConflictError(
                "This project is finished."
                if project.status == FINISHED
                else "This project isn’t finished yet."
            )
        return project, me
