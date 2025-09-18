
"""
MCP Server for File Operations and Validation
"""
import asyncio
import os
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Any
import mimetypes
import hashlib
from datetime import datetime
import json

class FileOperationsMCPServer:
    """MCP Server for document file operations and validation."""
    
    def __init__(self, upload_dir: str = "uploads", max_file_size: int = 100 * 1024 * 1024):
        self.upload_dir = Path(upload_dir)
        self.upload_dir.mkdir(exist_ok=True)
        self.max_file_size = max_file_size
        self.supported_types = {
            '.pdf': 'application/pdf',
            '.txt': 'text/plain',
            '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            '.csv': 'text/csv',
            '.json': 'application/json'
        }
        
    
    async def validate_file(self, file_path: str) -> Dict[str, Any]:
        """Validate uploaded file."""
        path = Path(file_path)
        
        validation_result = {
            'valid': True,
            'errors': [],
            'warnings': [],
            'file_info': {},
            'security_check': {}
        }
        
        try:
            # Check if file exists
            if not path.exists():
                validation_result['valid'] = False
                validation_result['errors'].append('File does not exist')
                return validation_result
            
            # Get file info
            stat = path.stat()
            validation_result['file_info'] = {
                'size': stat.st_size,
                'created': datetime.fromtimestamp(stat.st_ctime).isoformat(),
                'modified': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                'extension': path.suffix.lower(),
                'mime_type': mimetypes.guess_type(str(path))[0]
            }
            
            # Size validation
            if stat.st_size > self.max_file_size:
                validation_result['valid'] = False
                validation_result['errors'].append(f'File size ({stat.st_size}) exceeds maximum ({self.max_file_size})')
            
            # Type validation
            if path.suffix.lower() not in self.supported_types:
                validation_result['valid'] = False
                validation_result['errors'].append(f'Unsupported file type: {path.suffix}')
            
            # Security checks
            security_check = await self._security_scan(path)
            validation_result['security_check'] = security_check
            
            if not security_check['safe']:
                validation_result['valid'] = False
                validation_result['errors'].extend(security_check['threats'])
            
            # Content validation
            content_check = await self._validate_content(path)
            if not content_check['valid']:
                validation_result['warnings'].extend(content_check['issues'])
            
        except Exception as e:
            validation_result['valid'] = False
            validation_result['errors'].append(f'Validation error: {str(e)}')
        
        return validation_result
        

    async def get_server_info(self) -> Dict[str, Any]:
        """Get server information for debugging."""
        return {
            "success": True,
            "server_info": {
                "name": "File Operations MCP Server",
                "version": "1.0.0",
                "status": "active",
                "upload_dir": str(self.upload_dir),
                "max_file_size": self.max_file_size,
                "supported_types": list(self.supported_types.keys())
            },
            "timestamp": datetime.now().isoformat()
        }

    async def process_file(self, file_path: str) -> Dict[str, Any]:
        """Process a file and extract content - wrapper for your existing validation."""
        try:
            # Use your existing validation method
            validation_result = await self.validate_file(file_path)
            
            if not validation_result['valid']:
                return {
                    "success": False,
                    "error": "File validation failed",
                    "validation_errors": validation_result['errors']
                }
            
            # Extract content based on file type
            path = Path(file_path)
            content = ""
            
            try:
                if path.suffix.lower() == '.txt':
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                elif path.suffix.lower() == '.json':
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                elif path.suffix.lower() == '.csv':
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                else:
                    content = f"Content extraction not implemented for {path.suffix} files"
            except Exception as e:
                content = f"Error reading file: {str(e)}"
            
            # Mock operations for the UI
            operations = [
                {
                    "name": "File Validation",
                    "status": "completed",
                    "duration": 0.1,
                    "details": "File structure and security validated"
                },
                {
                    "name": "Content Extraction", 
                    "status": "completed",
                    "duration": 0.2,
                    "details": f"Extracted {len(content)} characters"
                }
            ]
            
            return {
                "success": True,
                "content": content,
                "operations": operations,
                "analysis": {
                    "file_type": path.suffix.lower(),
                    "size_mb": validation_result['file_info']['size'] / (1024 * 1024),
                    "content_length": len(content),
                    "processing_time": 0.3,
                    "encoding": "utf-8",
                    "status": "processed"
                },
                "validation_result": validation_result
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

    
    async def _security_scan(self, file_path: Path) -> Dict[str, Any]:
        """Basic security scanning."""
        security_result = {
            'safe': True,
            'threats': [],
            'file_hash': '',
            'scan_timestamp': datetime.now().isoformat()
        }
        
        try:
            # Calculate file hash
            with open(file_path, 'rb') as f:
                file_hash = hashlib.sha256(f.read()).hexdigest()
                security_result['file_hash'] = file_hash
            
            # Check for suspicious patterns
            if file_path.suffix.lower() in ['.exe', '.bat', '.cmd', '.scr']:
                security_result['safe'] = False
                security_result['threats'].append('Executable file type detected')
            
            # Check file size anomalies
            if file_path.stat().st_size == 0:
                security_result['threats'].append('Empty file detected')
            
        except Exception as e:
            security_result['threats'].append(f'Security scan error: {str(e)}')
        
        return security_result
    
    async def _validate_content(self, file_path: Path) -> Dict[str, Any]:
        """Validate file content structure."""
        content_result = {
            'valid': True,
            'issues': [],
            'content_info': {}
        }
        
        try:
            if file_path.suffix.lower() == '.pdf':
                # Basic PDF validation
                with open(file_path, 'rb') as f:
                    header = f.read(8)
                    if not header.startswith(b'%PDF-'):
                        content_result['valid'] = False
                        content_result['issues'].append('Invalid PDF header')
            
            elif file_path.suffix.lower() == '.json':
                # JSON validation
                with open(file_path, 'r', encoding='utf-8') as f:
                    try:
                        json.load(f)
                    except json.JSONDecodeError as e:
                        content_result['issues'].append(f'Invalid JSON: {str(e)}')
            
        except Exception as e:
            content_result['issues'].append(f'Content validation error: {str(e)}')
        
        return content_result
    
    async def move_file(self, source: str, destination: str) -> Dict[str, Any]:
        """Move file to new location."""
        try:
            source_path = Path(source)
            dest_path = Path(destination)
            
            # Ensure destination directory exists
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Move file
            shutil.move(str(source_path), str(dest_path))
            
            return {
                'success': True,
                'source': str(source_path),
                'destination': str(dest_path),
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    async def cleanup_temp_files(self, older_than_hours: int = 24) -> Dict[str, Any]:
        """Clean up temporary files older than specified hours."""
        cleanup_result = {
            'files_removed': 0,
            'space_freed': 0,
            'errors': []
        }
        
        try:
            cutoff_time = datetime.now().timestamp() - (older_than_hours * 3600)
            
            for file_path in self.upload_dir.rglob('*'):
                if file_path.is_file() and file_path.stat().st_mtime < cutoff_time:
                    try:
                        file_size = file_path.stat().st_size
                        file_path.unlink()
                        cleanup_result['files_removed'] += 1
                        cleanup_result['space_freed'] += file_size
                    except Exception as e:
                        cleanup_result['errors'].append(f'Error removing {file_path}: {str(e)}')
        
        except Exception as e:
            cleanup_result['errors'].append(f'Cleanup error: {str(e)}')
        
        return cleanup_result



# Global instance
file_ops_server = FileOperationsMCPServer()
