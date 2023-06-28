class CSVDiffError(Exception):
    """Base exception class for csvdiff package."""
    pass


class DiffError(CSVDiffError):
    """Raised when computing a diff fails."""

    def __init__(self, message: str, filename: str = "") -> None:
        self.filename = filename
        super().__init__(message)

    def __str__(self) -> str:
        if self.filename:
            return f"[{self.filename}] {self.args[0]}"
        return self.args[0]


class PatchError(CSVDiffError):
    """Raised when applying a diff patch fails."""

    def __init__(self, message: str, key: str = "") -> None:
        self.key = key
        super().__init__(message)

    def __str__(self) -> str:
        if self.key:
            return f"patch error at key '{self.key}': {self.args[0]}"
        return self.args[0]


class MergeConflictError(CSVDiffError):
    """Raised when a three-way merge encounters an unresolvable conflict."""

    def __init__(self, message: str, key: str = "", field: str = "") -> None:
        self.key = key
        self.field = field
        super().__init__(message)

    def __str__(self) -> str:
        if self.key and self.field:
            return f"merge conflict at key '{self.key}', field '{self.field}': {self.args[0]}"
        return self.args[0]


class NormalizationError(CSVDiffError):
    """Raised when row normalization encounters an invalid configuration."""

    def __init__(self, message: str, field: str = "") -> None:
        self.field = field
        super().__init__(message)

    def __str__(self) -> str:
        if self.field:
            return f"normalization error in field '{self.field}': {self.args[0]}"
        return self.args[0]
