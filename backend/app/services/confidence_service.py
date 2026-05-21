"""
Confidence aggregation service.
"""
from typing import Dict, List


class ConfidenceService:
    @staticmethod
    def summarize(confidence_scores: List[float]) -> Dict[str, float]:
        if not confidence_scores:
            return {
                "document_confidence": 0.0,
                "min_page_confidence": 0.0,
                "max_page_confidence": 0.0,
            }
        return {
            "document_confidence": sum(confidence_scores) / len(confidence_scores),
            "min_page_confidence": min(confidence_scores),
            "max_page_confidence": max(confidence_scores),
        }
