"""Imports every table so `Base.metadata` is complete. Modules must not import this."""

from app.core.db import Base
from app.modules.auth import models as _auth  # noqa: F401
from app.modules.content import models as _content  # noqa: F401
from app.modules.gamification import models as _gamification  # noqa: F401
from app.modules.practice import models as _practice  # noqa: F401
from app.modules.srs import models as _srs  # noqa: F401

metadata = Base.metadata
