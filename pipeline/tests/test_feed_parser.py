from datetime import UTC, datetime

from pipeline.adapters.feed_parser import (
    MAX_CONTENT_LENGTH,
    FeedparserParser,
)

RSS_WITH_ENCODED = b"""<?xml version="1.0"?>
<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/">
  <channel>
    <title>Feed</title>
    <item>
      <title>Encoded</title>
      <link>https://example.com/encoded</link>
      <pubDate>Mon, 01 Jan 2024 00:00:00 GMT</pubDate>
      <content:encoded><![CDATA[<p>Hello <b>world</b></p>]]></content:encoded>
      <description>ignored</description>
    </item>
  </channel>
</rss>
"""

RSS_WITH_DESCRIPTION = b"""<?xml version="1.0"?>
<rss version="2.0">
  <channel>
    <title>Feed</title>
    <item>
      <title>Snippet</title>
      <link>https://example.com/snippet</link>
      <pubDate>Tue, 02 Jan 2024 12:30:00 GMT</pubDate>
      <description>&lt;p&gt;plain snippet&lt;/p&gt;</description>
    </item>
  </channel>
</rss>
"""

ATOM = b"""<?xml version="1.0"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Atom Feed</title>
  <entry>
    <title>Atom Title</title>
    <link href="https://example.com/atom"/>
    <updated>2024-02-01T12:00:00Z</updated>
    <summary>atom summary</summary>
  </entry>
</feed>
"""

MIXED = b"""<?xml version="1.0"?>
<rss version="2.0">
  <channel>
    <title>Feed</title>
    <item>
      <title></title>
      <link>https://example.com/empty-title</link>
      <pubDate>Mon, 01 Jan 2024 00:00:00 GMT</pubDate>
      <description>body</description>
    </item>
    <item>
      <title>No link</title>
      <pubDate>Mon, 01 Jan 2024 00:00:00 GMT</pubDate>
      <description>body</description>
    </item>
    <item>
      <title>No date</title>
      <link>https://example.com/no-date</link>
      <description>body</description>
    </item>
    <item>
      <title>No content</title>
      <link>https://example.com/no-content</link>
      <pubDate>Mon, 01 Jan 2024 00:00:00 GMT</pubDate>
    </item>
    <item>
      <title>Valid</title>
      <link>https://example.com/valid</link>
      <pubDate>Mon, 01 Jan 2024 00:00:00 GMT</pubDate>
      <description>kept</description>
    </item>
  </channel>
</rss>
"""


def test_prefers_content_encoded_and_strips_tags() -> None:
    articles = FeedparserParser().parse(RSS_WITH_ENCODED)

    assert len(articles) == 1
    assert articles[0].title == "Encoded"
    assert str(articles[0].link) == "https://example.com/encoded"
    assert articles[0].published_at == datetime(2024, 1, 1, tzinfo=UTC)
    assert articles[0].content == "Hello world"
    assert articles[0].feed_title == "Feed"


def test_falls_back_to_description() -> None:
    articles = FeedparserParser().parse(RSS_WITH_DESCRIPTION)

    assert len(articles) == 1
    assert articles[0].title == "Snippet"
    assert articles[0].content == "plain snippet"
    assert articles[0].published_at == datetime(2024, 1, 2, 12, 30, tzinfo=UTC)


def test_parses_atom() -> None:
    articles = FeedparserParser().parse(ATOM)

    assert len(articles) == 1
    assert articles[0].title == "Atom Title"
    assert str(articles[0].link) == "https://example.com/atom"
    assert articles[0].published_at == datetime(2024, 2, 1, 12, 0, tzinfo=UTC)
    assert articles[0].content == "atom summary"
    assert articles[0].feed_title == "Atom Feed"


def test_keeps_articles_from_feed_without_title() -> None:
    feed = RSS_WITH_DESCRIPTION.replace(b"<title>Feed</title>", b"")

    articles = FeedparserParser().parse(feed)

    assert len(articles) == 1
    assert articles[0].feed_title is None


def test_drops_entries_missing_required_fields() -> None:
    articles = FeedparserParser().parse(MIXED)

    assert len(articles) == 1
    assert articles[0].title == "Valid"


def test_truncates_content() -> None:
    body = "x" * (MAX_CONTENT_LENGTH + 50)
    feed = f"""<?xml version="1.0"?>
<rss version="2.0">
  <channel>
    <title>Feed</title>
    <item>
      <title>Long</title>
      <link>https://example.com/long</link>
      <pubDate>Mon, 01 Jan 2024 00:00:00 GMT</pubDate>
      <description>{body}</description>
    </item>
  </channel>
</rss>
""".encode()
    articles = FeedparserParser().parse(feed)

    assert len(articles) == 1
    assert len(articles[0].content) == MAX_CONTENT_LENGTH
