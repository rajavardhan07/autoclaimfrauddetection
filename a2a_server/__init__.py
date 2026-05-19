"""
A2A Server Package — Official A2A SDK Implementation.

Each agent runs as an independent A2A-compliant microservice using
the official a2a-sdk Python package (v1.0.x). The Orchestrator
discovers agents via Agent Cards and delegates tasks using the
A2A JSON-RPC 2.0 protocol.

Agents:
    - Enrichment (port 8001)  — enrichment_a2a.py
    - Analyzer   (port 8002)  — analyzer_a2a.py
    - Report Gen (port 8003)  — report_a2a.py
"""
