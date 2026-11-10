"""Insight 360 Customer Segmentation Module."""
from src.customer_segmentation.rfm import RFMEngine
from src.customer_segmentation.clustering import CustomerSegmenter, SEGMENT_RECOMMENDATIONS

__all__ = [
    "RFMEngine",
    "CustomerSegmenter",
    "SEGMENT_RECOMMENDATIONS",
]
