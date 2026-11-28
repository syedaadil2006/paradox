import warnings

warnings.filterwarnings("ignore", category=SyntaxWarning)  # parsing project code must not pollute output

from .engine.core import VERSION as __version__  # noqa: F401
