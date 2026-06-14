from __future__ import annotations

import json
from typing import Any

from aiohttp import web

from inventory_api.repositories.stock_repository import OperationInput
from inventory_api.services.inventory_service import InventoryService


def _parse_operation(payload: dict[str, Any]) -> OperationInput:
    required = ("sku", "qty", "warehouse")
    missing = [field for field in required if field not in payload]
    if missing:
        raise ValueError(f"Missing fields: {', '.join(missing)}")

    qty = int(payload["qty"])
    if qty <= 0:
        raise ValueError("qty must be positive")

    return OperationInput(
        sku=str(payload["sku"]),
        qty=qty,
        warehouse=str(payload["warehouse"]),
    )


class InventoryHandlers:
    def __init__(self, service: InventoryService) -> None:
        self._service = service

    async def create_receipt(self, request: web.Request) -> web.Response:
        return await self._create_operation(request, self._service.create_receipt)

    async def create_issue(self, request: web.Request) -> web.Response:
        return await self._create_operation(request, self._service.create_issue)

    async def _create_operation(self, request: web.Request, handler) -> web.Response:
        try:
            payload = await request.json()
            operation = _parse_operation(payload)
            result = await handler(operation)
            return web.json_response(result, status=201)
        except (json.JSONDecodeError, TypeError, ValueError) as exc:
            return web.json_response({"error": str(exc)}, status=400)

    async def get_stock(self, request: web.Request) -> web.Response:
        warehouse = request.query.get("warehouse")
        if not warehouse:
            return web.json_response({"error": "warehouse is required"}, status=400)

        sku = request.query.get("sku")
        rows = await self._service.get_stock(warehouse, sku)
        return web.json_response({"items": rows})

    async def get_summary(self, request: web.Request) -> web.Response:
        top_n_raw = request.query.get("top_n", "5")
        try:
            top_n = int(top_n_raw)
            if top_n <= 0:
                raise ValueError
        except ValueError:
            return web.json_response({"error": "top_n must be a positive integer"}, status=400)

        summary = await self._service.get_summary(top_n=top_n)
        return web.json_response(summary)
