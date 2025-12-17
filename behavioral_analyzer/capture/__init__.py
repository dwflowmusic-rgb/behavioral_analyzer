"""Inicialização do package capture com exports atualizados."""

from behavioral_analyzer.capture.base import (
    Monitor,
    MonitorError,
    MonitorSetupError,
    MonitorStartError,
    MonitorStopError,
)

from behavioral_analyzer.capture.process import ProcessMonitor
from behavioral_analyzer.capture.filesystem import FilesystemMonitor
from behavioral_analyzer.capture.network import NetworkMonitor
from behavioral_analyzer.capture.orquestrador import (
    CaptureOrchestrator,
    TargetApplicationCrashError,
)

__all__ = [
    # Base
    "Monitor",
    "MonitorError",
    "MonitorSetupError",
    "MonitorStartError",
    "MonitorStopError",
    # Monitors concretos
    "ProcessMonitor",
    "FilesystemMonitor", 
    "NetworkMonitor",
    # Orquestrador
    "CaptureOrchestrator",
    "TargetApplicationCrashError",
]
