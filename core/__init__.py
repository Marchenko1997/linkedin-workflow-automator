from actions.connect_action import ConnectAction
from actions.follow_action import FollowAction
from actions.like_action import LikeAction
from actions.runner import ActionRunner
from core.behavior import BehaviorMixin
from core.browser import BrowserMixin
from core.lifecycle import Session
from core.navigation import Navigator
from core.navigator import NavigatorMixin
from core.session import SessionMixin
from core.storage import Storage
from core.storage import StorageMixin


class LinkedInBot(
    SessionMixin,
    NavigatorMixin,
    BehaviorMixin,
    BrowserMixin,
    StorageMixin,
):
    def __init__(self):
        self.playwright = None
        self._action_count = 0
        self.session = Session()
        self.navigator = Navigator(self.session)
        self.storage = Storage()
        self.runner = ActionRunner(self.session, self.navigator, self)

        self.like_action = LikeAction(self.session, self.navigator, self.storage, self.runner, self)
        self.follow_action = FollowAction(self.session, self.navigator, self.storage, self.runner, self)
        self.connect_action = ConnectAction(self.session, self.navigator, self.storage, self)

    @property
    def page(self):
        return self.session.page

    @page.setter
    def page(self, value):
        self.session.page = value

    @property
    def context(self):
        return self.session.context

    @context.setter
    def context(self, value):
        self.session.context = value

    @property
    def liked(self):
        return self.storage.liked

    @property
    def followed(self):
        return self.storage.followed

    @property
    def connected(self):
        return self.storage.connected

    def like(self, *args, **kwargs):
        return self.like_action.like(*args, **kwargs)

    def follow(self, *args, **kwargs):
        return self.follow_action.follow(*args, **kwargs)

    def connect(self, *args, **kwargs):
        return self.connect_action.connect(*args, **kwargs)
