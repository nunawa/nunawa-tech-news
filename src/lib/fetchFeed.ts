import {
  GetObjectCommand,
  ListObjectsV2Command,
  S3Client,
} from "@aws-sdk/client-s3";
import { feedSchema, type Feed } from "./schema";

function createClient(): S3Client {
  const accountId = import.meta.env.ACCOUNT_ID;
  const accessKeyId = import.meta.env.ACCESS_KEY_ID;
  const secretAccessKey = import.meta.env.SECRET_ACCESS_KEY;

  if (!accountId || !accessKeyId || !secretAccessKey) {
    throw new Error(
      "Missing required environment variables: ACCOUNT_ID, ACCESS_KEY_ID, SECRET_ACCESS_KEY",
    );
  }

  return new S3Client({
    region: "auto",
    endpoint: `https://${accountId}.r2.cloudflarestorage.com`,
    credentials: { accessKeyId, secretAccessKey },
  });
}

async function fetchFeedByKey(client: S3Client, key: string): Promise<Feed> {
  const response = await client.send(
    new GetObjectCommand({ Bucket: "technews-feed", Key: key }),
  );

  if (!response.Body) {
    throw new Error(`Empty response body for key: ${key}`);
  }

  const rawData = JSON.parse(await response.Body.transformToString("utf-8"));
  const validated = feedSchema.parse(rawData);

  // 重複除外: linkでユニークにする
  const articles = validated.articles.filter(
    (a, i, self) => self.findIndex((b) => b.link === a.link) === i,
  );

  return { uploadedAt: response.LastModified, articles };
}

export async function fetchFeed(): Promise<Feed> {
  return fetchFeedByKey(createClient(), "feed.json");
}

export async function fetchArchiveFeed(date: string): Promise<Feed> {
  return fetchFeedByKey(createClient(), `archive/feed-${date}.json`);
}

export async function fetchArchiveDates(): Promise<string[]> {
  const response = await createClient().send(
    new ListObjectsV2Command({
      Bucket: "technews-feed",
      Prefix: "archive/feed-",
    }),
  );

  return (response.Contents ?? [])
    .map(
      (obj) => obj.Key?.match(/archive\/feed-(\d{4}-\d{2}-\d{2})\.json/)?.[1],
    )
    .filter((date): date is string => !!date)
    .sort((a, b) => b.localeCompare(a)) // 新しい順
    .slice(1); // 最新の1件はfeed.jsonと重複するので除外
}
