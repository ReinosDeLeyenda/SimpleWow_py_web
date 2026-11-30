from __future__ import annotations
import time
from collections import deque
from threading import Lock
from typing import TYPE_CHECKING, Any, Dict, List, Optional
from .definitions import ChatMessageType, ChatTag, Language, LogLevel, PlayerClass, Race, enum_name
from .ui import GameUI

if TYPE_CHECKING:
    from .auth import WorldServerInfo, WorldServerList
    from .character import Character
    from .chat import ChatMessage
    from .game import Game

class WebSessionUI(GameUI):
    def __init__(self) -> None:
        self.game: Optional["Game"] = None
        self.log_level: LogLevel = LogLevel.Info
        self.realms_raw: List["WorldServerInfo"] = []
        self.characters_raw: List["Character"] = []
        self.characters: List[Dict[str, Any]] = []
        self.chat_history: deque = deque(maxlen=300)
        self.logs: deque = deque(maxlen=100)
        self.state: str = "connecting"
        self.last_error: str = ""
        self._lock = Lock()

    def update(self) -> None:
        time.sleep(0.05)

    def exit(self) -> None:
        with self._lock:
            self.state = "disconnected"

    def present_realm_list(self, realm_list: "WorldServerList") -> None:
        realms = list(realm_list)
        with self._lock:
            self.realms_raw = realms
        if realms and self.game is not None:
            self.game.connect_to(realms[0])
        else:
            self.log_line("No se encontraron reinos disponibles.", LogLevel.Error)
            if self.game is not None:
                self.game.exit()

    def present_character_list(self, characters: "List[Character]") -> None:
        with self._lock:
            self.characters_raw = list(characters)
            self.characters = [
                {
                    "index": i,
                    "guid": str(c.guid),
                    "name": c.name,
                    "level": c.level,
                    "race": enum_name(Race, c.race),
                    "class": enum_name(PlayerClass, c.player_class),
                }
                for i, c in enumerate(self.characters_raw)
            ]
            self.state = "characters"

    def present_chat_message(self, message: "ChatMessage") -> None:
        if message.language == Language.Addon:
            return
        chat_type = message.sender.type
        if chat_type == ChatMessageType.Whisper and self.game:
            self.game.world.last_whisperers.append(message.sender.sender)
        tags = []
        if message.chat_tag & ChatTag.Gm:
            tags.append("GM")
        if message.chat_tag & ChatTag.Afk:
            tags.append("AFK")
        if message.chat_tag & ChatTag.Dnd:
            tags.append("DND")
        payload = {
            "type": chat_type.name,
            "channel": message.sender.channel_name,
            "sender": message.sender.sender,
            "tags": tags,
            "text": message.message,
        }
        with self._lock:
            self.chat_history.append(payload)

    def log(self, message: str, level: LogLevel = LogLevel.Info) -> None:
        if level >= self.log_level and message.strip():
            with self._lock:
                self.logs.append({"level": level.name, "text": message})
                if level == LogLevel.Error:
                    self.last_error = message

    def log_line(self, message: str = "", level: LogLevel = LogLevel.Info) -> None:
        self.log(message, level)

    def log_exception(self, message: str) -> None:
        self.log(f"[EXCEPTION] {message}", LogLevel.Error)

    def read_line(self) -> str:
        return ""

    def read_key(self, timeout: Optional[float] = None) -> Optional[str]:
        return None

