# Security

## Report a vulnerability

Please don't open a public issue. Report it privately: on the repository's **Security** tab, choose **Report a vulnerability**. If that isn't there, open an issue that only asks how to reach us privately, with no details.

Tell us what's affected, how to reproduce it, and what someone could do with it. We'll answer there, and keep you posted until it's fixed. When the fix is out, we publish an advisory, and credit you if you'd like.

## Supported versions

Before 1.0.0, only the latest release gets fixes. Starfen has no release yet, so until then, report against `main`.

| Version | Gets fixes |
| --- | --- |
| Latest release | Yes |
| Older releases | No, please upgrade |

## Limits on purpose

Some limits aren't vulnerabilities, and the [server's README](https://github.com/starfen-labs/starfen/blob/main/server/README.md#what-doesnt-keep-others-out) names them. For one, Working Agents act with your own access, so Starfen can't confine them, and a key that can give agents work is as good as full access.
