"""Evaluation set: an internal handbook for a fictional company, Larkspur Cloud.

Each answerable question has one gold document. Questions come in three styles
so the eval shows where each retriever wins and loses:
  exact      - reuses the document's wording
  paraphrase - same meaning, different words
  typo       - misspellings and informal phrasing
Plus unanswerable questions, where the right behaviour is to abstain.
"""

DOCS = [
    (
        "refunds",
        "Refund policy",
        "Customers can request a full refund within 30 days of purchase. After 30 days we offer prorated account credit "
        "instead of cash. Refunds are returned to the original payment method within 5 to 10 business days. "
        "Annual plans cancelled mid-term are not refunded but remain active until the end of the term.",
    ),
    (
        "sso",
        "Single sign-on",
        "SAML single sign-on is available on the Business and Enterprise plans. Supported identity providers are Okta, "
        "Azure AD and Google Workspace. Admins enable SSO under Settings, Security, Identity provider. "
        "Once SSO is enforced, password login is disabled for all members except the account owner.",
    ),
    (
        "rate-limits",
        "API rate limits",
        "The public API allows 600 requests per minute per API key on paid plans and 60 per minute on the free plan. "
        "Exceeding the limit returns HTTP 429 with a Retry-After header. Bulk endpoints count as one request per call "
        "regardless of how many records they contain.",
    ),
    (
        "data-residency",
        "Data residency",
        "Customer data is stored in the region chosen at signup: EU (Frankfurt), UK (London) or US (Virginia). "
        "Data never leaves the chosen region except for encrypted backups, which are kept in a second data centre "
        "within the same region. Moving an existing workspace to another region requires a support ticket.",
    ),
    (
        "backups",
        "Backups and recovery",
        "Databases are backed up every hour and backups are retained for 35 days. Point-in-time recovery is available "
        "for the last 7 days on Enterprise plans. The recovery point objective is one hour and the recovery time "
        "objective is four hours.",
    ),
    (
        "uptime",
        "Service level agreement",
        "Enterprise customers have a 99.95 percent monthly uptime commitment. If uptime falls below the commitment, "
        "customers receive service credits of 10 percent of the monthly fee for each 0.1 percent below target, capped "
        "at 50 percent. Scheduled maintenance announced 72 hours in advance is excluded.",
    ),
    (
        "seats",
        "Adding and removing seats",
        "Workspace admins can add seats at any time and are charged a prorated amount for the rest of the billing "
        "period. Removing a seat takes effect at the next renewal date. Guest users with view-only access do not use "
        "a paid seat.",
    ),
    (
        "invoices",
        "Invoices and billing",
        "Invoices are issued on the first day of each billing period and are payable within 30 days. Enterprise "
        "customers can pay by bank transfer; all other plans pay by card. VAT is added for customers in the UK and EU "
        "unless a valid VAT number is provided.",
    ),
    (
        "export",
        "Exporting your data",
        "Admins can export all workspace data as JSON or CSV from Settings, Data, Export. Exports are prepared in the "
        "background and a download link is emailed when ready. Links expire after 48 hours.",
    ),
    (
        "deletion",
        "Account deletion",
        "When a workspace is deleted, data is soft deleted for 14 days so it can be restored by support. After 14 days "
        "it is permanently erased from production systems, and from backups once those backups expire.",
    ),
    (
        "encryption",
        "Encryption",
        "All data is encrypted in transit with TLS 1.2 or higher and at rest with AES-256. Enterprise customers can "
        "bring their own key through AWS KMS. Keys are rotated every 90 days.",
    ),
    (
        "audit-logs",
        "Audit logs",
        "Audit logs record sign-ins, permission changes, exports and API key creation. Logs are retained for one year "
        "on Enterprise and 90 days on Business. They can be streamed to Splunk or Datadog.",
    ),
    (
        "webhooks",
        "Webhooks",
        "Webhooks send an HTTP POST to your endpoint when a record is created, updated or deleted. Each request is "
        "signed with an HMAC SHA-256 signature in the X-Larkspur-Signature header. Failed deliveries are retried with "
        "exponential backoff for up to 24 hours.",
    ),
    (
        "api-keys",
        "API keys",
        "API keys are created per workspace by admins. A key can be scoped to read-only or read-write access. Keys do "
        "not expire automatically, but unused keys are flagged after 180 days.",
    ),
    (
        "support-hours",
        "Support hours",
        "Standard support is available Monday to Friday, 8am to 6pm UK time, by email and chat. Enterprise customers "
        "get 24/7 phone support for priority one incidents with a 30 minute response target.",
    ),
    (
        "onboarding",
        "Enterprise onboarding",
        "Enterprise customers are assigned a solutions engineer for the first 90 days. Onboarding includes a kickoff "
        "call, data migration support and two admin training sessions.",
    ),
    (
        "trial",
        "Free trial",
        "New workspaces get a 14 day free trial of the Business plan with no card required. At the end of the trial "
        "the workspace moves to the free plan unless a paid plan is selected.",
    ),
    (
        "free-plan",
        "Free plan limits",
        "The free plan supports up to 3 members, 1,000 records and 1 GB of file storage. Automations and SSO are not "
        "included.",
    ),
    (
        "storage",
        "File storage",
        "Paid plans include 100 GB of file storage per workspace. Individual uploads are limited to 2 GB. Additional "
        "storage can be bought in 100 GB blocks.",
    ),
    (
        "automations",
        "Automations",
        "Automations run actions when a trigger fires, such as sending an email when a record changes status. "
        "Business plans include 5,000 automation runs per month and Enterprise plans are unlimited. Runs that fail are "
        "shown in the automation history with the error message.",
    ),
    (
        "mobile",
        "Mobile apps",
        "Native apps are available for iOS 16 and Android 12 or later. Offline mode lets users view and edit recently "
        "opened records, which sync when the device reconnects.",
    ),
    (
        "integrations",
        "Integrations",
        "Built-in integrations connect to Slack, Microsoft Teams, Salesforce and HubSpot. Integrations are set up by "
        "admins under Settings, Integrations and use OAuth, so no passwords are stored.",
    ),
    (
        "gdpr",
        "GDPR and data requests",
        "Larkspur Cloud acts as a data processor and offers a data processing agreement to every customer. Subject "
        "access and erasure requests are handled by the customer as controller, using the export and delete tools.",
    ),
    (
        "status",
        "Status page and incidents",
        "Live service status is published at the status page, and customers can subscribe to email or SMS updates. "
        "A post-incident report is published within five business days of any major incident.",
    ),
]

# (question, gold_doc_id or None, style)
QUESTIONS = [
    ("How many days do customers have to request a full refund?", "refunds", "exact"),
    ("If I cancel my yearly subscription halfway, do I get money back?", "refunds", "paraphrase"),
    ("can i get my mony back after a month", "refunds", "typo"),
    ("Which identity providers are supported for SAML single sign-on?", "sso", "exact"),
    ("Can we log in with Okta?", "sso", "paraphrase"),
    ("does sso turn off pasword login", "sso", "typo"),
    ("What is the API rate limit per minute on paid plans?", "rate-limits", "exact"),
    ("What happens when I send too many API calls?", "rate-limits", "paraphrase"),
    ("why am i getting 429 erors", "rate-limits", "typo"),
    ("Which regions can customer data be stored in?", "data-residency", "exact"),
    ("Can we keep our data inside the UK?", "data-residency", "paraphrase"),
    ("how to move workspace to diffrent region", "data-residency", "typo"),
    ("How long are backups retained?", "backups", "exact"),
    ("How much data could we lose in a disaster?", "backups", "paraphrase"),
    ("what is the RTO and RPO", "backups", "typo"),
    ("What is the monthly uptime commitment for Enterprise?", "uptime", "exact"),
    ("What compensation do we get if the service goes down?", "uptime", "paraphrase"),
    ("sla credits how much", "uptime", "typo"),
    ("How are seats charged when added mid billing period?", "seats", "exact"),
    ("Do people who only look at things need a paid licence?", "seats", "paraphrase"),
    ("remove a seat when does it take efect", "seats", "typo"),
    ("When are invoices issued and when are they payable?", "invoices", "exact"),
    ("Can we pay by bank transfer instead of card?", "invoices", "paraphrase"),
    ("is vat charged for uk customers", "invoices", "typo"),
    ("How do admins export workspace data?", "export", "exact"),
    ("Can I download everything we have stored as a spreadsheet?", "export", "paraphrase"),
    ("export link expired how long do they last", "export", "typo"),
    ("What happens to data when a workspace is deleted?", "deletion", "exact"),
    ("Can support bring back a workspace I removed by mistake?", "deletion", "paraphrase"),
    ("delted workspace restore", "deletion", "typo"),
    ("Is data encrypted at rest and in transit?", "encryption", "exact"),
    ("Can we manage our own encryption keys?", "encryption", "paraphrase"),
    ("how often are keys rotatd", "encryption", "typo"),
    ("What events do audit logs record?", "audit-logs", "exact"),
    ("Can we send our activity history to our SIEM?", "audit-logs", "paraphrase"),
    ("audit log retention busines plan", "audit-logs", "typo"),
    ("How are webhook requests signed?", "webhooks", "exact"),
    ("How do I verify a callback really came from you?", "webhooks", "paraphrase"),
    ("webhook retry how long", "webhooks", "typo"),
    ("Can API keys be scoped to read-only access?", "api-keys", "exact"),
    ("Do our integration tokens ever stop working on their own?", "api-keys", "paraphrase"),
    ("api key expiry", "api-keys", "typo"),
    ("What are the standard support hours?", "support-hours", "exact"),
    ("Who can I call at 3am if production is broken?", "support-hours", "paraphrase"),
    ("suport hours weekend", "support-hours", "typo"),
    ("What is included in enterprise onboarding?", "onboarding", "exact"),
    ("Will someone help us migrate when we sign the big contract?", "onboarding", "paraphrase"),
    ("solutions enginer for how long", "onboarding", "typo"),
    ("How long is the free trial?", "trial", "exact"),
    ("Do I need to enter a credit card to try it?", "trial", "paraphrase"),
    ("what happens when trial ends", "trial", "typo"),
    ("How many members does the free plan support?", "free-plan", "exact"),
    ("What are the limits if we don't pay anything?", "free-plan", "paraphrase"),
    ("free plan record limt", "free-plan", "typo"),
    ("What is the maximum size of an individual upload?", "storage", "exact"),
    ("We are running out of space for attachments, what can we do?", "storage", "paraphrase"),
    ("how many gb storage paid plan", "storage", "typo"),
    ("How many automation runs are included on Business plans?", "automations", "exact"),
    ("Where can I see why a workflow rule failed?", "automations", "paraphrase"),
    ("automaton runs per month enterprise", "automations", "typo"),
    ("Which iOS and Android versions are supported by the mobile apps?", "mobile", "exact"),
    ("Can I use the phone app on a plane without wifi?", "mobile", "paraphrase"),
    ("andriod version supported", "mobile", "typo"),
    ("Which built-in integrations are available?", "integrations", "exact"),
    ("Does it connect to our CRM?", "integrations", "paraphrase"),
    ("slack integration setup", "integrations", "typo"),
    ("Do you offer a data processing agreement?", "gdpr", "exact"),
    ("A customer asked us to delete their personal information, who handles that?", "gdpr", "paraphrase"),
    ("gdpr erasure request", "gdpr", "typo"),
    ("Where is live service status published?", "status", "exact"),
    ("How do I find out if there is an outage right now?", "status", "paraphrase"),
    ("incident report how many days", "status", "typo"),
    # unanswerable: the handbook does not cover these
    ("What is the price of the Enterprise plan?", None, "unanswerable"),
    ("Who is the CEO of Larkspur Cloud?", None, "unanswerable"),
    ("Do you have an office in Singapore?", None, "unanswerable"),
    ("Is there a desktop app for Linux?", None, "unanswerable"),
    ("What programming language is the backend written in?", None, "unanswerable"),
    ("Can I pay with cryptocurrency?", None, "unanswerable"),
    ("Is the product HIPAA compliant?", None, "unanswerable"),
    ("How many employees does the company have?", None, "unanswerable"),
]
