import pytest
from command.query import Query


class TestQueryParsing:
    def setup_method(self):
        self.parser = Query()

    def test_basic_select_from_where(self):
        q = """
        FROM contacts
        SELECT firstname, lastname, email
        WHERE email = 'justin@example.com'
        LIMIT 10
        """
        parsed = self.parser.parse(q)
        assert parsed["object_type"] == "contacts"
        assert parsed["select"] == ["firstname", "lastname", "email"]
        assert parsed["limit"] == 10
        assert len(parsed["filters"]) == 1
        f = parsed["filters"][0]
        assert f["propertyName"] == "email"
        assert f["operator"] == "EQ"
        assert f["value"] == "justin@example.com"

    def test_select_star(self):
        q = """
        FROM deals
        SELECT *
        LIMIT 5
        """
        parsed = self.parser.parse(q)
        assert parsed["object_type"] == "deals"
        assert parsed["select"] == ["*"]
        assert parsed["limit"] == 5

    def test_and_or_logic(self):
        q = """
        FROM contacts
        WHERE email = 'a@example.com' OR email = 'b@example.com'
        """
        parsed = self.parser.parse(q)
        assert parsed["filter_logic"] == "OR"
        assert len(parsed["filters"]) == 2

    def test_in_operator(self):
        q = """
        FROM contacts
        WHERE email IN ('a@example.com','b@example.com')
        """
        parsed = self.parser.parse(q)
        f = parsed["filters"][0]
        assert f["operator"] == "IN"
        assert f["values"] == ["a@example.com", "b@example.com"]

    def test_join_parsing(self):
        q = """
        FROM contacts
        JOIN deals ON contact_to_deal
        SELECT contacts.firstname, deals.amount
        """
        parsed = self.parser.parse(q)
        assert parsed["object_type"] == "contacts"
        assert parsed["join"]["object"] == "deals"
        assert parsed["join"]["association"] == "contact_to_deal"

    def test_graphql_mode(self):
        q = """
        GRAPHQL {
          CRM {
            contact(uniqueIdentifier: "id", uniqueIdentifierValue: "123") {
              firstname
            }
          }
        }
        """
        parsed = self.parser.parse(q)
        assert parsed["mode"] == "graphql"
        assert "CRM" in parsed["graphql"]
