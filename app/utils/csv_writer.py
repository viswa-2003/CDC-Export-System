import csv
import aiofiles
from typing import List, Dict, Any, AsyncGenerator
import os
from datetime import datetime

class AsyncCSVWriter:
    def __init__(self, filepath: str):
        self.filepath = filepath
        self.file = None
        self.writer = None
        
    async def __aenter__(self):
        self.file = await aiofiles.open(self.filepath, mode='w', newline='', encoding='utf-8')
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.file:
            await self.file.close()
            
    async def write_header(self, headers: List[str]):
        await self.file.write(','.join(headers) + '\n')
        
    async def write_row(self, row: Dict[str, Any], headers: List[str]):
        # Convert row to list in header order
        row_data = []
        for header in headers:
            value = row.get(header, '')
            if isinstance(value, datetime):
                value = value.isoformat()
            elif value is None:
                value = ''
            else:
                value = str(value)
            # Escape commas and quotes - fixed version without backslash in f-string
            if ',' in value or '"' in value:
                # Replace double quotes with two double quotes for CSV escaping
                escaped_value = value.replace('"', '""')
                value = f'"{escaped_value}"'
            row_data.append(value)
        await self.file.write(','.join(row_data) + '\n')
        
    async def write_rows(self, rows: List[Dict[str, Any]], headers: List[str]):
        for row in rows:
            await self.write_row(row, headers)

async def write_export_file(filename: str, headers: List[str], rows: AsyncGenerator[Dict, None]):
    """Write export data to CSV file"""
    filepath = os.path.join('/app/output', filename)
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    
    row_count = 0
    async with AsyncCSVWriter(filepath) as writer:
        await writer.write_header(headers)
        async for row in rows:
            await writer.write_row(row, headers)
            row_count += 1
            
    return filepath, row_count
