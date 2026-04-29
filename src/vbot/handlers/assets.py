"""Handlers for assets."""

from __future__ import annotations

from typing import TYPE_CHECKING

from loguru import logger
from vclient import (
    books_service,
    campaigns_service,
    chapters_service,
    characters_service,
    users_service,
)

from vbot.db.models.campaign import DBCampaignBook, DBCharacter

if TYPE_CHECKING:
    from vclient.models import Asset

__all__ = ["delete_asset_handler"]


async def _delete_character_asset(asset: Asset, *, on_behalf_of: str) -> None:
    """Delete a character asset.

    Args:
        asset: The asset to delete; must have ``character_id`` set.
        on_behalf_of: API ID of the Discord user making the request.
    """
    db_character = await DBCharacter.get_or_none(api_id=asset.character_id)
    if db_character is None:
        logger.warning("Character not found", asset_id=asset.id)
        return

    await characters_service(on_behalf_of=on_behalf_of).delete_asset(
        character_id=asset.character_id, asset_id=asset.id
    )


async def _delete_campaign_asset(asset: Asset, *, on_behalf_of: str) -> None:
    """Delete a campaign asset.

    Args:
        asset: The asset to delete; must have ``campaign_id`` set.
        on_behalf_of: API ID of the Discord user making the request.
    """
    await campaigns_service(on_behalf_of=on_behalf_of).delete_asset(
        campaign_id=asset.campaign_id, asset_id=asset.id
    )


async def _delete_campaignbook_asset(asset: Asset, *, on_behalf_of: str) -> None:
    """Delete a campaign-book asset.

    Args:
        asset: The asset to delete; must have ``book_id`` set.
        on_behalf_of: API ID of the Discord user making the request.
    """
    db_book = await DBCampaignBook.get_or_none(api_id=asset.book_id)
    if db_book is None:
        logger.warning("Book not found", asset_id=asset.id)
        return
    await db_book.fetch_related("campaign")

    await books_service(
        on_behalf_of=on_behalf_of, campaign_id=db_book.campaign.api_id
    ).delete_asset(book_id=asset.book_id, asset_id=asset.id)


async def _delete_campaignchapter_asset(asset: Asset, *, on_behalf_of: str) -> None:
    """Delete a campaign-chapter asset.

    Resolve the chapter's parent campaign via the local DB cache (the chapter's owning
    book is already on the asset), then issue the delete.

    Args:
        asset: The asset to delete; must have ``chapter_id`` and ``book_id`` set.
        on_behalf_of: API ID of the Discord user making the request.
    """
    db_book = await DBCampaignBook.get_or_none(api_id=asset.book_id)
    if db_book is None:
        logger.warning("Book not found for chapter asset", asset_id=asset.id)
        return
    await db_book.fetch_related("campaign")

    await chapters_service(
        on_behalf_of=on_behalf_of, campaign_id=db_book.campaign.api_id, book_id=asset.book_id
    ).delete_asset(chapter_id=asset.chapter_id, asset_id=asset.id)


async def _delete_user_asset(asset: Asset, *, on_behalf_of: str) -> None:
    """Delete a user asset.

    Args:
        asset: The asset to delete; must have ``user_parent_id`` set.
        on_behalf_of: API ID of the Discord user making the request.
    """
    await users_service(on_behalf_of=on_behalf_of).delete_asset(
        user_id=asset.user_parent_id, asset_id=asset.id
    )


async def delete_asset_handler(asset: Asset, *, user_api_id: str) -> None:
    """Delete an asset by dispatching on which parent-id field is populated.

    Order is most-specific first: chapter > book > character > campaign > user. Assets
    that are company-only (or have no parent fields populated) are a no-op.

    Args:
        asset: The asset to delete.
        user_api_id: API ID of the Discord user making the request.
    """
    if asset.chapter_id:
        await _delete_campaignchapter_asset(asset, on_behalf_of=user_api_id)
    elif asset.book_id:
        await _delete_campaignbook_asset(asset, on_behalf_of=user_api_id)
    elif asset.character_id:
        await _delete_character_asset(asset, on_behalf_of=user_api_id)
    elif asset.campaign_id:
        await _delete_campaign_asset(asset, on_behalf_of=user_api_id)
    elif asset.user_parent_id:
        await _delete_user_asset(asset, on_behalf_of=user_api_id)
    else:
        logger.debug("Asset has no actionable parent id; nothing to delete", asset_id=asset.id)
