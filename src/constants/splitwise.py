"""Constants related to Splitwise integration.

This module contains all the constants used for interacting with the Splitwise API,
including payload keys, default values, and other configuration parameters.
"""

# Standard library
import json
from enum import IntEnum, StrEnum
from pathlib import Path
from typing import Dict

# Local application
from src.common.env import get_env

# Splitwise API pagination settings
SPLITWISE_PAGE_SIZE = 50  # Maximum allowed by Splitwise API


# Field name for deleted expense timestamp in Splitwise API response
DELETED_AT_FIELD = "deleted_at"

# Keywords used to identify refund/credit transactions in descriptions
REFUND_KEYWORDS = ("refund", "credit", "return")

# Split type constants for transaction categorization
SPLIT_TYPE_SELF = "self"
SPLIT_TYPE_SPLIT = "split"
SPLIT_TYPE_PARTNER = "partner"


class SubcategoryMapper:
    """Manages Splitwise subcategory ID mappings.

    Loads mappings from config/splitwise_category_ids.json and provides
    convenient access to subcategory IDs by snake_case names.
    """

    def __init__(self):
        self._ids: Dict[str, int] = {}
        self._names: Dict[int, str] = {}
        self._parents_by_id: Dict[int, str] = {}
        self._parents_by_name: Dict[str, str] = {}
        self._ambiguous_names: set = set()
        self._load_mappings()

    def _load_mappings(self):
        """Load subcategory mappings from the JSON configuration file."""
        project_root = Path(__file__).parent.parent.parent
        json_path = project_root / "config" / "splitwise_category_ids.json"

        if not json_path.exists():
            return

        with open(json_path, "r") as f:
            data = json.load(f)

        # Build mapping from snake_case names to subcategory IDs
        category_mapping = data.get("category_mapping", {})

        for _, info in category_mapping.items():
            self._record_parent(info)
            subcategory = info.get("subcategory_name", "")
            subcategory_id = info.get("subcategory_id")

            if subcategory and subcategory_id:
                # Convert to snake_case: "Household supplies" -> "household_supplies"
                snake_case_name = (
                    subcategory.lower().replace("/", "_").replace(" ", "_")
                )
                self._ids[snake_case_name] = subcategory_id
                self._names[subcategory_id] = snake_case_name

    def _record_parent(self, info: dict) -> None:
        """Remember which parent category a subcategory id and name sit under."""
        parent = (info.get("category_name") or "").strip()
        leaf = (info.get("subcategory_name") or "").strip()
        if not parent or not leaf:
            return
        if info.get("subcategory_id") is not None:
            self._parents_by_id[info["subcategory_id"]] = parent
        # A name used under several parents ("Other") has no single parent
        if self._parents_by_name.get(leaf, parent) != parent:
            self._ambiguous_names.add(leaf)
        self._parents_by_name[leaf] = parent

    def parent_category(self, category_id=None, name=None):
        """The parent category ("Food and drink") of an expense's category.

        Splitwise puts an expense in a leaf ("Dining out"), so the parent
        comes from config/splitwise_category_ids.json: by id when given
        (ids are unique, unlike names such as "Other"), else by name when
        that name sits under one parent only. None when it can't be told.
        """
        if category_id is not None and category_id in self._parents_by_id:
            return self._parents_by_id[category_id]
        name = (name or "").strip()
        if name and name not in self._ambiguous_names:
            return self._parents_by_name.get(name)
        return None

    @property
    def ids(self) -> Dict[str, int]:
        """Get mapping of snake_case names to subcategory IDs."""
        return self._ids.copy()

    @property
    def names(self) -> Dict[int, str]:
        """Get mapping of subcategory IDs to snake_case names."""
        return self._names.copy()


# Module-level instance - instantiate where you need access to mapper methods
SUBCATEGORY_MAPPER = SubcategoryMapper()

# Convenient dict access for scripts that just need the ID mappings
SUBCATEGORY_IDS = SUBCATEGORY_MAPPER.ids
parent_category_for = SUBCATEGORY_MAPPER.parent_category


class SplitwiseUserId(IntEnum):
    SELF_EXPENSE = int(get_env("SPLITWISE_SELF_ID", "0"))
    PARTNER_EXPENSE = int(get_env("SPLITWISE_PARTNER_ID", "0"))


class ExcludedSplitwiseDescriptions(StrEnum):
    """Well-known Splitwise-generated descriptions that should be excluded from budgeting exports.

    These are exact-match strings (after trimming and case-normalization) that represent
    settlement/payment style records rather than expense items.
    """

    SETTLE_ALL_BALANCES = "Settle all balances"
    PAYMENT = "Payment"
