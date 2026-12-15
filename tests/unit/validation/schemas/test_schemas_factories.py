from typing import cast
from unittest.mock import patch

import pytest
from jsonschema._format import FormatChecker
from jsonschema.protocols import Validator
from jsonschema_path import SchemaPath
from openapi_schema_validator import OAS30WriteValidator

from openapi_core.validation.schemas.exceptions import InvalidSchemaValue
from openapi_core.validation.schemas.factories import (
    DialectSchemaValidatorsFactory,
)
from openapi_core.validation.schemas.factories import SchemaValidatorsFactory


class MockValidator:
    FORMAT_CHECKER = FormatChecker()


class TestSchemaValidatorsFactoryFormatChecker:
    def test_registration_is_isolated_to_one_validator(self):
        factory = SchemaValidatorsFactory(OAS30WriteValidator)
        schema = SchemaPath.from_dict({"type": "string", "format": "color"})
        first = factory.create(schema, schema)
        second = factory.create(schema, schema)

        first.validator.format_checker.checks("color")(
            lambda value: value == "blue"
        )

        with pytest.raises(InvalidSchemaValue):
            first.validate("red")
        second.validate("red")
        factory.create(schema, schema).validate("red")

    def test_stateful_check_is_copied_for_each_validator(self):
        class FirstUseOnly:
            def __init__(self):
                self.used = False

            def __call__(self, value):
                if self.used:
                    return False
                self.used = True
                return True

        checker = FormatChecker([])
        checker.checks("first-use")(FirstUseOnly())
        factory = SchemaValidatorsFactory(OAS30WriteValidator, checker)
        schema = SchemaPath.from_dict(
            {"type": "string", "format": "first-use"}
        )

        first = factory.create(schema, schema)
        first.validate("one")
        with pytest.raises(InvalidSchemaValue):
            first.validate("two")
        factory.create(schema, schema).validate("three")


class TestDialectSchemaValidatorsFactoryCaching:
    def test_get_validator_class_for_dialect_is_cached(self):
        factory = DialectSchemaValidatorsFactory(
            schema_validator_cls=cast(type[Validator], MockValidator),
            default_jsonschema_dialect_id="http://json-schema.org/draft-04/schema#",
            format_checker=FormatChecker(),
        )

        with patch(
            "openapi_core.validation.schemas.factories.validator_for"
        ) as mock_validator_for:
            mock_validator_for.return_value = "MockedClass"

            # Call first time
            result1 = factory._get_validator_class_for_dialect(
                "http://json-schema.org/draft-04/schema#"
            )

            # Call second time with same dialect
            result2 = factory._get_validator_class_for_dialect(
                "http://json-schema.org/draft-04/schema#"
            )

            # Assert results are same
            assert result1 == "MockedClass"
            assert result2 == "MockedClass"

            # Assert `validator_for` was only called once because of cache
            mock_validator_for.assert_called_once_with(
                {"$schema": "http://json-schema.org/draft-04/schema#"},
                default=None,
            )

        # Let's also check with another dialect
        with patch(
            "openapi_core.validation.schemas.factories.validator_for"
        ) as mock_validator_for2:
            mock_validator_for2.return_value = "MockedClass2"

            result3 = factory._get_validator_class_for_dialect(
                "https://json-schema.org/draft/2020-12/schema"
            )
            assert result3 == "MockedClass2"
            mock_validator_for2.assert_called_once()
