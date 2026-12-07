"""Exceptions raised by the crg tools.

Every refusal carries a message that names the file or source and what was
expected, so it can be shown as is in an issue, a pull request or a log.
"""


class CrgError(Exception):
    """A step could not be completed. The message says why."""


class NetworkError(CrgError):
    """A remote service (ORCID, Crossref, GitHub) could not be reached or refused."""


class FrontMatterError(CrgError):
    """A page header is missing or is not valid YAML."""
