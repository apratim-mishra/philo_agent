"""
Personality loader - loads and manages personality configurations from YAML files.
"""

from pathlib import Path
from typing import Optional
from dataclasses import dataclass, field

import yaml

from philoagents.config import settings, PERSONALITY_CATEGORIES


@dataclass
class PersonalitySource:
    """A data source for a personality."""
    url: str
    title: str
    note: Optional[str] = None


@dataclass
class ChunkStrategy:
    """Chunking strategy configuration."""
    method: str = "sliding_window"
    chunk_size: int = 300
    overlap: int = 50
    min_chunk_size: Optional[int] = None
    max_chunk_size: Optional[int] = None
    delimiter: Optional[str] = None
    chapter_marker: Optional[str] = None
    split_on: Optional[str] = None


@dataclass
class Personality:
    """A personality configuration."""
    id: str
    name: str
    era: str
    description: str
    ethics: str  # low, medium, high
    system_prompt: str
    sources: list[PersonalitySource] = field(default_factory=list)
    chunk_strategy: ChunkStrategy = field(default_factory=ChunkStrategy)
    license: str = "PD"
    warning: Optional[str] = None
    category: str = "philosophers"


class PersonalityLoader:
    """Loads personality configurations from YAML files."""
    
    def __init__(self, personalities_dir: Optional[Path] = None):
        self.personalities_dir = personalities_dir or settings.personalities_dir
        self._cache: dict[str, Personality] = {}
        self._loaded = False
    
    def load_all(self) -> dict[str, Personality]:
        """Load all personalities from YAML files."""
        if self._loaded:
            return self._cache
        
        yaml_files = [
            ("philosophers.yaml", "philosophers"),
            ("leaders.yaml", "leaders"),
            ("modern.yaml", "modern"),
            ("controversial.yaml", "controversial"),
        ]
        
        for filename, category in yaml_files:
            filepath = self.personalities_dir / filename
            if filepath.exists():
                self._load_file(filepath, category)
        
        self._loaded = True
        return self._cache
    
    def _load_file(self, filepath: Path, category: str) -> None:
        """Load personalities from a single YAML file."""
        with open(filepath, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        
        if not data or "personalities" not in data:
            return
        
        for personality_id, config in data["personalities"].items():
            sources = [
                PersonalitySource(
                    url=s.get("url", ""),
                    title=s.get("title", ""),
                    note=s.get("note")
                )
                for s in config.get("sources", [])
            ]
            
            chunk_config = config.get("chunk_strategy", {})
            chunk_strategy = ChunkStrategy(
                method=chunk_config.get("method", "sliding_window"),
                chunk_size=chunk_config.get("chunk_size", 300),
                overlap=chunk_config.get("overlap", 50),
                min_chunk_size=chunk_config.get("min_chunk_size"),
                max_chunk_size=chunk_config.get("max_chunk_size"),
                delimiter=chunk_config.get("delimiter"),
                chapter_marker=chunk_config.get("chapter_marker"),
                split_on=chunk_config.get("split_on"),
            )
            
            personality = Personality(
                id=personality_id,
                name=config.get("name", personality_id),
                era=config.get("era", "Unknown"),
                description=config.get("description", ""),
                ethics=config.get("ethics", "low"),
                system_prompt=config.get("system_prompt", ""),
                sources=sources,
                chunk_strategy=chunk_strategy,
                license=config.get("license", "PD"),
                warning=config.get("warning"),
                category=category,
            )
            
            self._cache[personality_id] = personality
    
    def get(self, personality_id: str) -> Optional[Personality]:
        """Get a personality by ID."""
        self.load_all()
        return self._cache.get(personality_id)
    
    def list_all(self) -> list[Personality]:
        """List all available personalities."""
        self.load_all()
        return list(self._cache.values())
    
    def list_by_category(self, category: str) -> list[Personality]:
        """List personalities by category."""
        self.load_all()
        return [p for p in self._cache.values() if p.category == category]
    
    def list_by_ethics(self, ethics: str) -> list[Personality]:
        """List personalities by ethics level."""
        self.load_all()
        return [p for p in self._cache.values() if p.ethics == ethics]
    
    def get_safe_personalities(self) -> list[Personality]:
        """Get only low and medium ethics personalities."""
        self.load_all()
        return [p for p in self._cache.values() if p.ethics in ("low", "medium")]


# Global loader instance
personality_loader = PersonalityLoader()


def get_personality(personality_id: str) -> Optional[Personality]:
    """Convenience function to get a personality."""
    return personality_loader.get(personality_id)


def list_personalities() -> list[Personality]:
    """Convenience function to list all personalities."""
    return personality_loader.list_all()

