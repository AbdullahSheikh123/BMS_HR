import json
import threading
from typing import Any, Dict, List, Optional

class SembastDB:
    def __init__(self, filename: str):
        self.filename = filename
        self.lock = threading.Lock()
        self._ensure_file()

    def _ensure_file(self):
        try:
            open(self.filename, 'a').close()
        except Exception as e:
            print(f"Error ensuring DB file: {e}")

    def _read_lines(self) -> List[Dict[str, Any]]:
        with self.lock:
            with open(self.filename, 'r', encoding='utf-8') as f:
                return [json.loads(line) for line in f if line.strip()]

    def _write_lines(self, records: List[Dict[str, Any]]):
        with self.lock:
            with open(self.filename, 'w', encoding='utf-8') as f:
                for record in records:
                    f.write(json.dumps(record) + '\n')

    def get(self, key: str) -> Optional[Any]:
        for record in self._read_lines():
            if record.get('key') == key:
                value = record.get('value')
                if value is not None:
                    try:
                        return json.loads(value)
                    except Exception:
                        return value
                return None
        return None

    def set(self, key: str, value: Any):
        records = self._read_lines()
        found = False
        for record in records:
            if record.get('key') == key:
                record['value'] = json.dumps(value) if not isinstance(value, str) else value
                found = True
                break
        if not found:
            records.append({'key': key, 'value': json.dumps(value) if not isinstance(value, str) else value})
        self._write_lines(records)

    def delete(self, key: str) -> bool:
        records = self._read_lines()
        new_records = [r for r in records if r.get('key') != key]
        if len(new_records) == len(records):
            return False
        self._write_lines(new_records)
        return True

    def append_to_list(self, key: str, item: Any):
        data = self.get(key)
        if not isinstance(data, list):
            data = []
        data.append(item)
        self.set(key, data)

    def get_all(self, key: str) -> List[Any]:
        data = self.get(key)
        return data if isinstance(data, list) else [] 