import json
import unittest

from slack_sdk.scim.v1.internal_utils import _to_dict_without_not_given, _to_snake_cased
from slack_sdk.scim.v1.user import User, UserAddress


class TEstInternals(unittest.TestCase):
    def setUp(self):
        pass

    def tearDown(self):
        pass

    def test_snake_cased(self):
        response_body = """{"totalResults":441,"itemsPerPage":1,"startIndex":1,"schemas":["urn:scim:schemas:core:1.0"],"Resources":[{"schemas":["urn:scim:schemas:core:1.0"],"id":"W111","externalId":"","meta":{"created":"2020-08-13T04:15:35-07:00","location":"https://api.slack.com/scim/v1/Users/W111"},"userName":"test-app","nickName":"test-app","name":{"givenName":"","familyName":""},"displayName":"","profileUrl":"https://test-test-test.enterprise.slack.com/team/test-app","title":"","timezone":"America/Los_Angeles","active":true,"emails":[{"value":"botuser@slack-bots.com","primary":true}],"photos":[{"value":"https://secure.gravatar.com/avatar/xxx.jpg","type":"photo"}],"groups":[]}]}"""
        result = _to_snake_cased(json.loads(response_body))
        self.assertEqual(result["start_index"], 1)
        self.assertIsNotNone(result["resources"][0]["id"])

    def test_snake_cased_list_of_plain_values(self):
        result = _to_snake_cased({"schemas": ["urn:scim:schemas:core:1.0", "urn:scim:schemas:extension:enterprise:1.0"]})
        self.assertEqual(result["schemas"], ["urn:scim:schemas:core:1.0", "urn:scim:schemas:extension:enterprise:1.0"])

    def test_to_dict_converts_keys_of_dicts_inside_lists(self):
        user = {
            "user_name": "cal",
            "name": {"given_name": "C", "family_name": "Henderson"},
            "addresses": [{"street_address": "500 Howard St.", "postal_code": "94105", "primary": True}],
        }
        result = _to_dict_without_not_given(user)
        self.assertEqual(
            result["addresses"],
            [{"streetAddress": "500 Howard St.", "postalCode": "94105", "primary": True}],
        )
        # A plain dict and a User object must build the same request body
        self.assertEqual(result, User(**user).to_dict())

    def test_to_dict_keeps_other_list_values(self):
        result = _to_dict_without_not_given(
            {
                "schemas": ["urn:scim:schemas:core:1.0"],
                "addresses": [UserAddress(street_address="500 Howard St."), {"streetAddress": "1 Main St."}],
            }
        )
        self.assertEqual(result["schemas"], ["urn:scim:schemas:core:1.0"])
        self.assertEqual(result["addresses"], [{"streetAddress": "500 Howard St."}, {"streetAddress": "1 Main St."}])

    def test_to_dict_prefers_to_dict_of_dict_subclasses_inside_lists(self):
        class Address(dict):
            def to_dict(self):
                return {"streetAddress": self["line1"]}

        result = _to_dict_without_not_given(
            {"addresses": [Address(line1="500 Howard St."), {"street_address": "1 Main St.", "primary": False}]}
        )
        self.assertEqual(
            result["addresses"],
            [{"streetAddress": "500 Howard St."}, {"streetAddress": "1 Main St.", "primary": False}],
        )
