from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.sql import func
from .base import Base


class AIPrompt(Base):
    __tablename__ = 'ai_prompts'
    
    id = Column(Integer, primary_key=True, index=True)
    
    prompt_type = Column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
        comment="Type of prompt: 'dm_system', 'dm_user', 'comment_system', 'comment_user'"
    )
    
    prompt_content = Column(
        Text,
        nullable=False,
        comment="The prompt template content"
    )
    
    description = Column(
        String(200),
        nullable=True,
        comment="Description of what this prompt does"
    )
    
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())





