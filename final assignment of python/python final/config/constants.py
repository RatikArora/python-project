"""
Constants for the Intelligent Document QA Platform.
"""

# Agent Names
class AgentNames:
    DOCUMENT_PARSER = "DocumentParserAgent"
    SUMMARIZER = "SummarizerAgent"
    ENTITY_EXTRACTOR = "EntityExtractorAgent"
    QA_AGENT = "QAAgent"
    VALIDATOR = "ValidatorAgent"

# File Types
SUPPORTED_FILE_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".txt": "text/plain",
    ".html": "text/html",
    ".htm": "text/html"
}

# Processing Constants
MAX_CHUNK_SIZE = 4000
CHUNK_OVERLAP = 200
MAX_SUMMARY_LENGTH = 500
MAX_ENTITIES_PER_DOCUMENT = 50

# Termination Conditions
TERMINATION_PHRASES = ["TASK_COMPLETE", "PROCESSING_FINISHED", "VALIDATION_PASSED"]
MAX_AGENT_TURNS = 10

# Entity Types
ENTITY_TYPES = [
    "PERSON",
    "ORGANIZATION", 
    "DATE",
    "LOCATION",
    "MONEY",
    "PERCENT",
    "TIME"
]
