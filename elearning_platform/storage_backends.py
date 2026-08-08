"""
S3 storage backends.

Static files are served straight from the bucket, while media files are private
and reached through short-lived signed URLs.
"""

from storages.backends.s3boto3 import S3Boto3Storage


class StaticStorage(S3Boto3Storage):
    """Public static assets - collected by collectstatic"""

    location = 'static'
    default_acl = None
    querystring_auth = False


class MediaStorage(S3Boto3Storage):
    """User uploads - private, served via signed URLs"""

    location = 'media'
    default_acl = None
    querystring_auth = True
    file_overwrite = False
