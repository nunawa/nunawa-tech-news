import {
  GetObjectCommand,
  ListObjectsV2Command,
  S3Client,
} from "@aws-sdk/client-s3";
import { formatDateJST } from "./format";
import { feedSchema, type Feed } from "./schema";

declare const KeyBrand: unique symbol;
declare const LastModifiedBrand: unique symbol;
declare const DesiredSlugBrand: unique symbol;

type Key = string & { readonly [KeyBrand]: true };
type LastModified = Date & { readonly [LastModifiedBrand]: true };
type DesiredSlug = string & { readonly [DesiredSlugBrand]: true };

type ArchiveMetadata = {
  readonly key: Key;
  readonly lastModified: LastModified;
  readonly desiredSlug: DesiredSlug;
};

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

export async function fetchFeed(key: string): Promise<Feed> {
  const response = await createClient().send(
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

export async function ListArchives(): Promise<ArchiveMetadata[]> {
  const response = await createClient().send(
    new ListObjectsV2Command({
      Bucket: "technews-feed",
      Prefix: "archive/feed-",
    }),
  );

  return (response.Contents ?? [])
    .filter(
      (item): item is { Key: string; LastModified: Date } =>
        item.Key !== undefined && item.LastModified !== undefined,
    )
    .map((item) => ({
      key: item.Key as Key,
      lastModified: item.LastModified as LastModified,
      desiredSlug: formatDateJST(item.LastModified, "date") as DesiredSlug,
    }))
    .sort((a, b) => b.lastModified.getTime() - a.lastModified.getTime()) // 新しい順
    .slice(1); // 最新の1件はfeed.jsonと重複するので除外
}
