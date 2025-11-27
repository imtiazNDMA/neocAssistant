"""
Context-aware agent system with memory management for disaster management.
"""

import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from loguru import logger


# Import for backward compatibility
try:
    from services.rag_pipeline import rag_pipeline as default_rag_pipeline
except ImportError:
    default_rag_pipeline = None


@dataclass
class AgentMessage:
    """Represents a message in agent conversation."""

    id: str
    timestamp: datetime
    role: str  # 'user', 'assistant', 'system'
    content: str
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class AgentSession:
    """Represents an agent session with context and memory."""

    id: str
    created_at: datetime
    last_updated: datetime
    messages: List[AgentMessage]
    context: Dict[str, Any]
    user_id: Optional[str] = None
    disaster_type: Optional[str] = None
    location: Optional[str] = None
    severity_level: Optional[str] = None


class PakistanDisasterAgent:
    """Context-aware agent for Pakistan National Disaster Management Authority (NDMA) operations."""

    def __init__(self, rag_pipeline=None):
        self.sessions: Dict[str, AgentSession] = {}
        self.max_session_age_hours = 24
        self.max_messages_per_session = 50
        self.rag_pipeline = rag_pipeline or default_rag_pipeline

        # Disaster-specific context templates (Pakistan-focused)
        self.disaster_contexts = {
            "earthquake": {
                "key_concerns": [
                    "structural_integrity",
                    "aftershocks",
                    "injuries",
                    "utilities",
                    "building_collapse",
                    "communication_disruption",
                ],
                "immediate_actions": [
                    "evacuation",
                    "medical_response",
                    "search_rescue",
                    "emergency_shelters",
                ],
                "time_sensitivity": "critical",
                "pakistan_context": "Common in Kashmir, Balochistan, and northern regions",
            },
            "flood": {
                "key_concerns": [
                    "water_levels",
                    "contamination",
                    "evacuation_routes",
                    "electrical_hazards",
                    "disease_outbreaks",
                    "crop_damage",
                ],
                "immediate_actions": [
                    "evacuation",
                    "water_safety",
                    "infrastructure_protection",
                    "emergency_supplies",
                ],
                "time_sensitivity": "high",
                "pakistan_context": "Annual monsoon floods in Punjab, Sindh, KPK",
            },
            "cyclone": {
                "key_concerns": [
                    "wind_damage",
                    "storm_surge",
                    "coastal_flooding",
                    "power_outages",
                    "communication_failure",
                ],
                "immediate_actions": [
                    "shelter",
                    "evacuation",
                    "supply_preparation",
                    "coastal_protection",
                ],
                "time_sensitivity": "high",
                "pakistan_context": "Arabian Sea cyclones affecting coastal areas",
            },
            "landslide": {
                "key_concerns": [
                    "terrain_instability",
                    "burial_risks",
                    "road_blockage",
                    "communication_isolation",
                ],
                "immediate_actions": [
                    "evacuation",
                    "search_rescue",
                    "road_clearance",
                    "temporary_shelters",
                ],
                "time_sensitivity": "critical",
                "pakistan_context": "Common in mountainous regions like Murree, northern areas",
            },
            "drought": {
                "key_concerns": [
                    "water_shortage",
                    "crop_failure",
                    "livestock_loss",
                    "food_security",
                    "migration_pressures",
                ],
                "immediate_actions": [
                    "water_distribution",
                    "food_supplies",
                    "livestock_support",
                    "relief_camps",
                ],
                "time_sensitivity": "medium",
                "pakistan_context": "Chronic issue in Balochistan, Tharparkar",
            },
            "heatwave": {
                "key_concerns": [
                    "heat_stroke",
                    "dehydration",
                    "power_demand",
                    "healthcare_capacity",
                    "vulnerable_populations",
                ],
                "immediate_actions": [
                    "cooling_centers",
                    "hydration_stations",
                    "health_monitoring",
                    "power_management",
                ],
                "time_sensitivity": "high",
                "pakistan_context": "Summer heatwaves in urban and rural areas",
            },
            "industrial_accident": {
                "key_concerns": [
                    "chemical_hazards",
                    "explosion_risks",
                    "toxic_exposure",
                    "evacuation_complexity",
                ],
                "immediate_actions": [
                    "evacuation",
                    "hazard_containment",
                    "medical_response",
                    "environmental_monitoring",
                ],
                "time_sensitivity": "critical",
                "pakistan_context": "Industrial zones in Karachi, Lahore, Faisalabad",
            },
            "general": {
                "key_concerns": [
                    "public_safety",
                    "emergency_response",
                    "resource_allocation",
                    "communication_coordination",
                ],
                "immediate_actions": [
                    "assessment",
                    "coordination",
                    "resource_deployment",
                    "public_communication",
                ],
                "time_sensitivity": "high",
                "pakistan_context": "NDMA coordination across all provinces",
            },
        }

    async def process_message(
        self,
        message: str,
        session_id: Optional[str] = None,
        user_context: Optional[Dict[str, Any]] = None,
        stream: bool = False,
    ) -> Dict[str, Any]:
        """Process a message with context awareness and memory."""
        try:
            # Get or create session
            session = await self._get_or_create_session(session_id, user_context)

            # Add user message to session
            user_message = AgentMessage(
                id=str(uuid.uuid4()),
                timestamp=datetime.utcnow(),
                role="user",
                content=message,
                metadata=user_context,
            )
            session.messages.append(user_message)

            # Update session context
            await self._update_session_context(session, message, user_context)

            # Build enhanced context for RAG
            rag_context = await self._build_rag_context(session)

            # Process through RAG pipeline
            if stream:
                # For streaming, we'll need to handle this differently
                # For now, return non-streaming response
                rag_result = await self.rag_pipeline.process_query(
                    message, session_context=rag_context, stream=False
                )
            else:
                rag_result = await self.rag_pipeline.process_query(
                    message, session_context=rag_context, stream=False
                )

            # Add agent response to session
            assistant_message = AgentMessage(
                id=str(uuid.uuid4()),
                timestamp=datetime.utcnow(),
                role="assistant",
                content=rag_result["response"],
                metadata={
                    "sources": rag_result.get("sources", []),
                    "context_used": rag_context,
                },
            )
            session.messages.append(assistant_message)
            session.last_updated = datetime.utcnow()

            # Clean up old sessions
            await self._cleanup_old_sessions()

            return {
                "response": rag_result["response"],
                "session_id": session.id,
                "sources": rag_result.get("sources", []),
                "context": rag_context,
                "session_summary": await self._get_session_summary(session),
            }

        except Exception as e:
            logger.error(f"Error processing message in agent: {e}")
            raise

    async def _get_or_create_session(
        self, session_id: Optional[str], user_context: Optional[Dict[str, Any]] = None
    ) -> AgentSession:
        """Get existing session or create new one."""
        if session_id and session_id in self.sessions:
            session = self.sessions[session_id]
            session.last_updated = datetime.utcnow()
            return session

        # Create new session
        new_session_id = session_id or str(uuid.uuid4())
        session = AgentSession(
            id=new_session_id,
            created_at=datetime.utcnow(),
            last_updated=datetime.utcnow(),
            messages=[],
            context=user_context or {},
            user_id=user_context.get("user_id") if user_context else None,
        )

        self.sessions[new_session_id] = session
        logger.info(f"Created new agent session: {new_session_id}")
        return session

    async def _update_session_context(
        self,
        session: AgentSession,
        message: str,
        user_context: Optional[Dict[str, Any]] = None,
    ):
        """Update session context based on message and user input."""
        # Update with user context
        if user_context:
            session.context.update(user_context)

        # Extract disaster type if mentioned
        for disaster_type in self.disaster_contexts.keys():
            if disaster_type.lower() in message.lower():
                session.disaster_type = disaster_type
                session.context["disaster_type"] = disaster_type
                break

        # Update location if provided
        if "location" in session.context:
            session.location = session.context["location"]

        # Update severity if provided
        if "severity" in session.context:
            session.severity_level = session.context["severity"]

        # Add recent actions to context
        recent_actions = session.context.get("recent_actions", [])
        if len(recent_actions) > 10:  # Keep only last 10 actions
            recent_actions = recent_actions[-10:]
        session.context["recent_actions"] = recent_actions

    async def _build_rag_context(self, session: AgentSession) -> Dict[str, Any]:
        """Build enhanced context for RAG pipeline."""
        context = session.context.copy()

        # Add disaster-specific context
        if session.disaster_type and session.disaster_type in self.disaster_contexts:
            disaster_info = self.disaster_contexts[session.disaster_type]
            context["disaster_profile"] = disaster_info

        # Add conversation summary
        if len(session.messages) > 2:
            recent_messages = session.messages[-5:]  # Last 5 messages
            context["conversation_summary"] = [
                {
                    "role": msg.role,
                    "content": msg.content[:200] + "..."
                    if len(msg.content) > 200
                    else msg.content,
                }
                for msg in recent_messages
            ]

        # Add session metadata
        context["session_info"] = {
            "session_id": session.id,
            "message_count": len(session.messages),
            "session_duration": str(datetime.utcnow() - session.created_at),
        }

        return context

    async def _get_session_summary(self, session: AgentSession) -> Dict[str, Any]:
        """Get summary of current session."""
        return {
            "session_id": session.id,
            "message_count": len(session.messages),
            "disaster_type": session.disaster_type,
            "location": session.location,
            "severity_level": session.severity_level,
            "duration_minutes": int(
                (datetime.utcnow() - session.created_at).total_seconds() / 60
            ),
        }

    async def _cleanup_old_sessions(self):
        """Remove old sessions to prevent memory leaks."""
        cutoff_time = datetime.utcnow() - timedelta(hours=self.max_session_age_hours)

        sessions_to_remove = []
        for session_id, session in self.sessions.items():
            if session.last_updated < cutoff_time:
                sessions_to_remove.append(session_id)

        for session_id in sessions_to_remove:
            del self.sessions[session_id]
            logger.info(f"Cleaned up old session: {session_id}")

    async def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session details."""
        if session_id not in self.sessions:
            return None

        session = self.sessions[session_id]
        return {
            "session_id": session.id,
            "created_at": session.created_at.isoformat(),
            "last_updated": session.last_updated.isoformat(),
            "messages": [asdict(msg) for msg in session.messages],
            "context": session.context,
            "disaster_type": session.disaster_type,
            "location": session.location,
            "severity_level": session.severity_level,
        }

    async def list_sessions(
        self, user_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List all sessions (optionally filtered by user)."""
        sessions = []
        for session in self.sessions.values():
            if user_id and session.user_id != user_id:
                continue

            sessions.append(await self._get_session_summary(session))

        return sorted(sessions, key=lambda x: x["session_id"])

    def get_agent_stats(self) -> Dict[str, Any]:
        """Get agent system statistics."""
        return {
            "active_sessions": len(self.sessions),
            "total_messages": sum(
                len(session.messages) for session in self.sessions.values()
            ),
            "disaster_types_detected": len(
                set(s.disaster_type for s in self.sessions.values() if s.disaster_type)
            ),
            "supported_disasters": list(self.disaster_contexts.keys()),
        }


# Global agent instance
pakistan_disaster_agent = PakistanDisasterAgent()
