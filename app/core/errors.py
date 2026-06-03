INTERNAL_SERVER_ERROR_MESSAGE = "Internal Server Error"


class NoResultFoundError(Exception):
    """Exception raised when no results are found for a given query.

    Args:
        message (str): Description of what was not found

    """

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class PDFProcessingError(Exception):
    """Exception raised when PDF processing fails.

    Args:
        message (str): Description of the PDF processing error

    """

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class ImageProcessingError(Exception):
    """Exception raised when image processing fails.

    Args:
        message (str): Description of the image processing error

    """

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class InvalidConfigContentError(Exception):
    """Exception raised when the configuration content is invalid.

    Args:
        message (str): Description of the invalid configuration content

    """

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class InvalidPageRangeError(Exception):
    """Exception raised when the page range is invalid.

    Args:
        message (str): Description of the invalid page range

    """

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message
