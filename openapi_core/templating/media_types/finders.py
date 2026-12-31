"""OpenAPI core templating media types finders module"""

import fnmatch
from typing import Mapping
from typing import Tuple

from jsonschema_path import SchemaPath
from werkzeug.http import parse_options_header

from openapi_core.templating.media_types.datatypes import MediaType
from openapi_core.templating.media_types.exceptions import MediaTypeNotFound


class MediaTypeFinder:
    def __init__(self, content: SchemaPath):
        self.content = content

    def get_first(self) -> MediaType:
        mimetype, media_type = next(self.content.items())
        return MediaType(mimetype, {}, media_type)

    def find(self, mimetype: str) -> MediaType:
        if mimetype is None:
            raise MediaTypeNotFound(mimetype, list(self.content.keys()))

        mime_type, parameters = self._parse_mimetype(mimetype)

        # simple mime type
        for m in [mimetype, mime_type]:
            if m in self.content:
                return MediaType(mime_type, parameters, self.content / m)

        # range mime type
        if mime_type:
            for key, value in self.content.str_items():
                if fnmatch.fnmatch(mime_type, key):
                    return MediaType(key, parameters, value)

        raise MediaTypeNotFound(mimetype, list(self.content.str_keys()))

    def _parse_mimetype(self, mimetype: str) -> Tuple[str, Mapping[str, str]]:
        """Parse a media type according to RFC 9110.

        See https://www.rfc-editor.org/rfc/rfc9110.html#name-parameters

        Parameter names are case-insensitive. Parameter values are
        case-sensitive except "charset".
        """
        mime_type, parameters = parse_options_header(mimetype)
        if "charset" in parameters:
            parameters["charset"] = parameters["charset"].lower()
        return mime_type.lower(), parameters
