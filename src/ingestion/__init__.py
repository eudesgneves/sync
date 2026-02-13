from src.ingestion.endpoints import ENDPOINTS, EndpointConfig

# run_landing: import direto de src.ingestion.landing para evitar ciclo (entities -> core -> ingestion -> entities)
__all__ = ["ENDPOINTS", "EndpointConfig"]
