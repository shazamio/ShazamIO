# Security policy

## Supported versions

Fixes land in the newest release on [PyPI](https://pypi.org/project/shazamio/). Check that the problem still happens there before you report it.

## What counts as a vulnerability

`shazamio` sends requests to Shazam and Apple on your behalf, with whatever you hand it to send: a proxy address with its credentials, or an HTTP client or session of your own with its cookies and headers. Report as a vulnerability:

- any way a proxy credential, a cookie or a header you passed lands in a log line, an error message or a request to another host;
- any way an answer from the service runs code or writes a file on your machine.

A wrong match, an empty chart or a method that stopped answering is a normal bug: report it with the [bug form](https://github.com/shazamio/ShazamIO/issues/new?template=bug_report.yml), where other users can find it.

## Reporting

Report privately through [GitHub private vulnerability reporting](https://github.com/shazamio/ShazamIO/security/advisories/new), not in a public issue. Include the code that triggers it and the `shazamio` version, with any credential replaced by a placeholder.

If that page does not open, open a [bug report](https://github.com/shazamio/ShazamIO/issues/new?template=bug_report.yml) that says only that you need a private contact, with no details: write `private contact` in each required field. You will get a contact in reply.
