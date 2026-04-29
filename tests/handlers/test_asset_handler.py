"""Tests for asset deletion handler."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest
from vclient.testing import AssetFactory

from vbot.db.models import DBCampaign, DBCampaignBook, DBCharacter
from vbot.handlers.assets import delete_asset_handler

pytestmark = pytest.mark.anyio


class TestDeleteCampaignAsset:
    """Tests for campaign parent type asset deletion."""

    async def test_calls_campaigns_service(self, mocker):
        """Verify campaign asset deletion calls campaigns_service.delete_asset."""
        # Given: a mocked campaigns_service
        service = AsyncMock()
        factory = mocker.patch(
            "vbot.handlers.assets.campaigns_service",
            return_value=service,
        )
        asset = AssetFactory.build(id="asset-001", campaign_id="campaign-001")

        # When: deleting the asset
        await delete_asset_handler(asset, user_api_id="user-001")

        # Then: campaigns_service was constructed with correct on_behalf_of
        factory.assert_called_once_with(on_behalf_of="user-001")
        # Then: delete_asset was called with correct IDs
        service.delete_asset.assert_awaited_once_with(
            campaign_id="campaign-001", asset_id="asset-001"
        )


class TestDeleteUserAsset:
    """Tests for user parent type asset deletion."""

    async def test_calls_users_service(self, mocker):
        """Verify user asset deletion calls users_service.delete_asset."""
        # Given: a mocked users_service
        service = AsyncMock()
        factory = mocker.patch(
            "vbot.handlers.assets.users_service",
            return_value=service,
        )
        asset = AssetFactory.build(id="asset-001", user_parent_id="user-001")

        # When: deleting the asset
        await delete_asset_handler(asset, user_api_id="user-001")

        # Then: users_service was constructed with on_behalf_of
        factory.assert_called_once_with(on_behalf_of="user-001")
        service.delete_asset.assert_awaited_once_with(user_id="user-001", asset_id="asset-001")


class TestDeleteCharacterAsset:
    """Tests for character parent type asset deletion."""

    async def test_calls_characters_service(self, db, mocker):
        """Verify character asset deletion fetches DB character and calls characters_service."""
        # Given: a campaign and character exist in the DB
        campaign = await DBCampaign.create(api_id="campaign-001", name="Test Campaign")
        await DBCharacter.create(
            api_id="char-001",
            name="Test Char",
            type="PLAYER",
            status="ALIVE",
            campaign=campaign,
        )

        # Given: a mocked characters_service
        service = AsyncMock()
        factory = mocker.patch(
            "vbot.handlers.assets.characters_service",
            return_value=service,
        )
        asset = AssetFactory.build(id="asset-001", character_id="char-001")

        # When: deleting the asset
        await delete_asset_handler(asset, user_api_id="user-001")

        # Then: characters_service was constructed with correct on_behalf_of
        factory.assert_called_once_with(on_behalf_of="user-001")
        service.delete_asset.assert_awaited_once_with(character_id="char-001", asset_id="asset-001")

    async def test_not_found_returns_early(self, db, mocker):
        """Verify early return when character not found in DB."""
        # Given: no character exists in the DB
        factory = mocker.patch(
            "vbot.handlers.assets.characters_service",
            return_value=AsyncMock(),
        )
        asset = AssetFactory.build(id="asset-001", character_id="nonexistent")

        # When: deleting the asset
        await delete_asset_handler(asset, user_api_id="user-001")

        # Then: characters_service was never called
        factory.assert_not_called()


class TestDeleteCampaignBookAsset:
    """Tests for campaignbook parent type asset deletion."""

    async def test_calls_books_service(self, db, mocker):
        """Verify campaignbook asset deletion fetches DB book and calls books_service."""
        # Given: a campaign and book exist in the DB
        campaign = await DBCampaign.create(api_id="campaign-001", name="Test Campaign")
        await DBCampaignBook.create(
            api_id="book-001", name="Test Book", number=1, campaign=campaign
        )

        # Given: a mocked books_service
        service = AsyncMock()
        factory = mocker.patch(
            "vbot.handlers.assets.books_service",
            return_value=service,
        )
        asset = AssetFactory.build(id="asset-001", book_id="book-001")

        # When: deleting the asset
        await delete_asset_handler(asset, user_api_id="user-001")

        # Then: books_service was constructed with correct on_behalf_of and campaign_id
        factory.assert_called_once_with(on_behalf_of="user-001", campaign_id="campaign-001")
        service.delete_asset.assert_awaited_once_with(book_id="book-001", asset_id="asset-001")

    async def test_not_found_returns_early(self, db, mocker):
        """Verify early return when book not found in DB."""
        # Given: no book exists in the DB
        factory = mocker.patch(
            "vbot.handlers.assets.books_service",
            return_value=AsyncMock(),
        )
        asset = AssetFactory.build(id="asset-001", book_id="nonexistent")

        # When: deleting the asset
        await delete_asset_handler(asset, user_api_id="user-001")

        # Then: books_service was never called
        factory.assert_not_called()


class TestDeleteCampaignChapterAsset:
    """Tests for campaignchapter parent type asset deletion."""

    async def test_calls_chapters_service(self, db, mocker):
        """Verify campaignchapter asset deletion resolves campaign via DB and calls chapters_service."""
        # Given: a campaign and book exist in the DB
        campaign = await DBCampaign.create(api_id="campaign-001", name="Test Campaign")
        await DBCampaignBook.create(
            api_id="book-001", name="Test Book", number=1, campaign=campaign
        )

        # Given: a mocked chapters_service
        service = AsyncMock()
        factory = mocker.patch("vbot.handlers.assets.chapters_service", return_value=service)
        asset = AssetFactory.build(id="asset-001", book_id="book-001", chapter_id="chapter-001")

        # When: deleting the asset
        await delete_asset_handler(asset, user_api_id="user-001")

        # Then: chapters_service was constructed with the resolved campaign_id and the asset's book_id
        factory.assert_called_once_with(
            on_behalf_of="user-001", campaign_id="campaign-001", book_id="book-001"
        )
        service.delete_asset.assert_awaited_once_with(
            chapter_id="chapter-001", asset_id="asset-001"
        )

    async def test_not_found_returns_early(self, db, mocker):
        """Verify early return when book not found in DB."""
        # Given: no book exists in the DB
        factory = mocker.patch("vbot.handlers.assets.chapters_service", return_value=AsyncMock())
        asset = AssetFactory.build(id="asset-001", book_id="nonexistent", chapter_id="chapter-001")

        # When: deleting the asset
        await delete_asset_handler(asset, user_api_id="user-001")

        # Then: chapters_service was never called
        factory.assert_not_called()


class TestDeleteAssetEdgeCases:
    """Tests for edge case parent IDs."""

    async def test_no_parent_ids_set_is_noop(self):
        """Verify an asset with no parent ids set is a no-op."""
        # Given: an asset with no parent ids
        asset = AssetFactory.build(id="asset-001")

        # When/Then: deleting does not raise
        await delete_asset_handler(asset, user_api_id="user-001")
