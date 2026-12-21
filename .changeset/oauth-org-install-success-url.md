---
"python-slack-sdk": patch
---

The default OAuth success page now sends an organization-wide install to the app's `manage/integrations/profile/<APP_ID>/workspaces/add` page, the path the [developing for Enterprise organizations](https://docs.slack.dev/enterprise/developing-for-enterprise-orgs) guide uses, in place of the older `manage/organization/apps/profile` path, which reaches the same page through an extra redirect. The page's browser link now opens that same page too, in place of `https://app.slack.com/client/None`.
