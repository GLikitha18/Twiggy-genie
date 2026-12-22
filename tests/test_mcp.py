from datetime import datetime
import asyncio
import uuid

import jwt

from backend.app.agent import _function_tools
from backend.app.auth import create_token
from backend.app.database import SessionLocal
from backend.app.models import RevokedToken, User
from backend.mcp_server import CommerceTokenVerifier, mcp


def test_eight_mcp_tools_are_registered_and_place_requires_approval():
    tools = mcp._tool_manager.list_tools()
    names = {tool.name for tool in tools}
    expected = {
        "search_restaurants", "get_menu", "add_to_cart", "view_cart",
        "preview_order", "place_order", "track_order", "cancel_order",
    }
    assert names == expected

    declarations = _function_tools(tools, allow_place_order=False)[0].function_declarations
    assert "place_order" not in {declaration.name for declaration in declarations}
    approved_declarations = _function_tools(tools, allow_place_order=True)[0].function_declarations
    assert {declaration.name for declaration in approved_declarations} == expected


def test_mcp_verifier_rejects_revoked_tokens():
    db = SessionLocal()
    user = User(
        email=f"mcp-verifier-{uuid.uuid4()}@twiggy.local",
        name="Verifier Test",
        city="Bengaluru",
        diet="veg",
        allergens=[],
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_token(user)
    token_payload = jwt.decode(token, "test-secret-for-phase-two-tests-123456", algorithms=["HS256"])
    db.close()
    verifier = CommerceTokenVerifier()

    async def verify():
        return await verifier.verify_token(token)

    verified = asyncio.run(verify())
    assert verified is not None
    assert verified.subject == str(user.id)

    db = SessionLocal()
    try:
        db.add(RevokedToken(
            token_id=token_payload["jti"],
            expires_at=datetime.fromtimestamp(token_payload["exp"]),
        ))
        db.commit()
    finally:
        db.close()
    assert asyncio.run(verify()) is None
