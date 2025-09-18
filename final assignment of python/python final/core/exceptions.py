"""
Custom exceptions for the Intelligent Document QA Platform.
"""

class DocumentQAException(Exception):
    """Base exception for the Document QA platform."""
    pass

class DocumentParsingError(DocumentQAException):
    """Raised when document parsing fails."""
    pass

class UnsupportedFileFormatError(DocumentQAException):
    """Raised when an unsupported file format is encountered."""
    pass

class ProcessingError(DocumentQAException):
    """Raised when document processing fails."""
    pass

class SummarizationError(DocumentQAException):
    """Raised when summarization fails."""
    pass

class EntityExtractionError(DocumentQAException):
    """Raised when entity extraction fails."""
    pass

class QAError(DocumentQAException):
    """Raised when Q&A processing fails."""
    pass

class ValidationError(DocumentQAException):
    """Raised when validation fails."""
    pass

class StorageError(DocumentQAException):
    """Raised when file storage operations fail."""
    pass

class AzureOpenAIError(DocumentQAException):
    """Raised when Azure OpenAI API calls fail."""
    pass
