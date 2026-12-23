# cogs/Moderation/warn_data.py
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any

AUTOMOD_SETTINGS = {
    'max_warns': 3,
    'auto_mute_duration': 24,
    'warn_decay_days': 7,
}


class WarnData:
    """Класс для хранения данных о предупреждениях"""

    def __init__(self):
        self.warns: Dict[int, List[Dict[str, Any]]] = {}
        self.punishments: Dict[int, Dict[str, Any]] = {}
        self.load_data()

    def load_data(self):
        if os.path.exists('data/warns.json'):
            try:
                with open('data/warns.json', 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.warns = {int(k): v for k, v in data.get('warns', {}).items()}
                    self.punishments = {int(k): v for k, v in data.get('punishments', {}).items()}
            except:
                pass

    def save_data(self):
        os.makedirs('data', exist_ok=True)
        with open('data/warns.json', 'w', encoding='utf-8') as f:
            json.dump({
                'warns': self.warns,
                'punishments': self.punishments
            }, f, ensure_ascii=False, indent=2)

    def add_warn(self, user_id: int, mod_id: int, reason: str = "Не указана", auto: bool = False) -> int:
        if user_id not in self.warns:
            self.warns[user_id] = []

        warn = {
            "time": datetime.now().timestamp(),
            "mod": mod_id,
            "reason": reason,
            "auto": auto
        }
        self.warns[user_id].append(warn)
        self.save_data()
        return len(self.warns[user_id])

    def remove_warn(self, user_id: int, warn_index: int = -1) -> Optional[Dict[str, Any]]:
        if user_id in self.warns and self.warns[user_id]:
            if warn_index == -1:
                removed = self.warns[user_id].pop()
            else:
                removed = self.warns[user_id].pop(warn_index)
            self.save_data()
            return removed
        return None

    def get_warn_count(self, user_id: int) -> int:
        if user_id not in self.warns:
            return 0

        current_time = datetime.now().timestamp()
        self.warns[user_id] = [
            w for w in self.warns[user_id]
            if current_time - w["time"] < AUTOMOD_SETTINGS['warn_decay_days'] * 86400
        ]

        return len(self.warns[user_id])

    def set_punishment(self, user_id: int, pun_type: str, duration_hours: int):
        until = datetime.now() + timedelta(hours=duration_hours)
        self.punishments[user_id] = {
            "type": pun_type,
            "until": until.timestamp()
        }
        self.save_data()

    def remove_punishment(self, user_id: int):
        if user_id in self.punishments:
            del self.punishments[user_id]
            self.save_data()

    def check_punishment(self, user_id: int) -> Optional[Dict[str, Any]]:
        if user_id in self.punishments:
            pun = self.punishments[user_id]
            if datetime.now().timestamp() < pun["until"]:
                return pun
            else:
                del self.punishments[user_id]
                self.save_data()
        return None


def setup(bot):
    pass