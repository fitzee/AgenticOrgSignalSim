import json
from typing import Dict, Any


class SignalRegistry:
    """
    A centralized registry to define and validate signal schemas.
    Ensures all emitted signals conform to the required JSON structure.
    """

    def __init__(self):
        self.signal_types = {
            "ticket_raised": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "ticket_assigned": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "ticket_acknowledged": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "ticket_closed": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "ticket_resolved": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "escalation_triggered": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "developer_escalation": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "incident_created": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "investigation_started": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "service_restarted": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "service_monitoring": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "config_adjusted": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "bugfix_started": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "bugfix_in_progress": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "bugfix_deployed": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "deployment_monitoring": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "feature_development_started": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "config_reverted": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "rollback_triggered": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "postmortem_triggered": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "feature_initiated": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "agent_message_sent": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "autoscaler_action": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "investigation_abandoned": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "customer_report_received": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "service_unavailable": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "error_rate_spike": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "db_connection_timeout": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "autoscaling_triggered": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "health_check_successful": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "autoscaling_normal": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "log_ingestion_status": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "message_sent": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "ack_received": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "feature_progress_monitoring": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "customer_impact_monitoring": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "feature_prioritized": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "roadmap_updated": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "code_review_requested": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            # Customer signal types
            "customer_complaint": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "customer_escalation": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "customer_feature_request": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "customer_inquiry": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "customer_credit_demand": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            # Executive signal types
            "executive_directive": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "priority_shift": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "executive_pressure": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "strategic_directive": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "agent_pressure": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            # Security signal types
            "security_alert": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "waf_rule_triggered": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "waf_blocked_request": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "waf_rate_limit_exceeded": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "waf_geolocation_block": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "waf_bot_detection": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "security_investigation": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "threat_detected": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "security_incident": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "ip_blocked": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "malware_detected": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "brute_force_attempt": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "data_breach_alert": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            # Rage quit and related signal types
            "developer_rage_quit": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "team_morale_decrease": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "knowledge_transfer_needed": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
            "other_developers_stressed": {"required_fields": ["type", "timestamp", "tags", "impact_description", "confidence_score"]},
        }

    def validate_signal(self, signal: Dict[str, Any]) -> bool:
        """
        Validate a signal against its schema.
        """
        signal_type = signal.get("type")
        if signal_type not in self.signal_types:
            raise ValueError(f"Unknown signal type: {signal_type}")

        required_fields = self.signal_types[signal_type]["required_fields"]
        for field in required_fields:
            if field not in signal:
                raise ValueError(f"Missing required field '{field}' in signal of type '{signal_type}'")

        return True

    def register_signal_type(self, signal_type: str, required_fields: list) -> None:
        """
        Register a new signal type with its required fields.
        """
        if signal_type in self.signal_types:
            raise ValueError(f"Signal type '{signal_type}' is already registered.")
        self.signal_types[signal_type] = {"required_fields": required_fields}