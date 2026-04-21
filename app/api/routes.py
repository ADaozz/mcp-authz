from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, status

from app.core.capability import Capability
from app.core.identity import IdentityContext
from app.core.invocation import InvocationRequest
from app.gateway.gateway import (
    AuthorizationError,
    CapabilityNotFoundError,
    InvocationExecutionError,
    InvocationGateway,
)
from app.gateway.exposure import ToolExposureFilter
from app.observability.audit import AuditLogger, AuditEntry
from app.registry.registry import CapabilityRegistry

router = APIRouter()


def _registry(request: Request) -> CapabilityRegistry:
    return request.app.state.registry


def _gateway(request: Request) -> InvocationGateway:
    return request.app.state.gateway


def _exposure(request: Request) -> ToolExposureFilter:
    return request.app.state.exposure_filter


def _audit(request: Request) -> AuditLogger:
    return request.app.state.audit_logger


@router.post("/capabilities", status_code=status.HTTP_201_CREATED)
async def register_capability(capability: Capability, request: Request) -> dict:
    registry = _registry(request)
    try:
        await registry.register(capability)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return {"status": "registered", "capability_id": capability.id}


@router.get("/capabilities", response_model=list[Capability])
async def list_capabilities(request: Request) -> list[Capability]:
    return await _registry(request).list()


@router.post("/capabilities/exposed", response_model=list[Capability])
async def list_exposed_capabilities(identity: IdentityContext, request: Request) -> list[Capability]:
    capabilities = await _registry(request).list()
    return await _exposure(request).filter(identity=identity, capabilities=capabilities)


@router.post("/invoke")
async def invoke_tool(invocation: InvocationRequest, request: Request) -> dict:
    gateway = _gateway(request)
    try:
        result = await gateway.invoke(invocation)
    except CapabilityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except InvocationExecutionError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    return {"result": result}


@router.get("/audit", response_model=list[AuditEntry])
async def list_audit_logs(request: Request) -> list[AuditEntry]:
    return await _audit(request).list()
