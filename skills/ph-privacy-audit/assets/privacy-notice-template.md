<!--
Privacy notice template for ph-notice-drafter (jurisdiction: ph).

How to use:
- Keep the section order. Each section's comment names the IRR item it covers
  (IRR-AMENDED Sec. 34(a)(2), items (a)-(i)) and where the facts come from.
- Replace every {{...}} with text built from report.json. Delete optional
  sections (marked OPTIONAL) when the report gives no reason to include them.
- Anything the code does not show stays a [[TO CONFIRM: ...]] placeholder.
- After each clause, add an evidence comment:
  <!-- evidence: file:line, ...; obligation: PH-DPA-... -->
- Plain language, "we" and "you". No legal quotes in the notice itself.
- Delete this comment block from the output.
-->

> DRAFT generated from code analysis. Review and complete every [[TO CONFIRM]] item with your DPO or lawyer before publishing.

# Privacy Notice

Last updated: [[TO CONFIRM: date]]

This notice explains what personal data {{app name}} collects, why, who receives it, how long we keep it, and the choices and rights you have.

## Who we are
<!-- IRR 34(a)(2)(g): identity and contact details of the controller. Source: not in code. -->

{{app name}} is operated by [[TO CONFIRM: organization's legal name]], [[TO CONFIRM: address]].

For privacy questions or requests, contact [[TO CONFIRM: privacy contact email or form]].

## What we collect
<!-- IRR 34(a)(2)(a): description of the personal data. Source: inventory.data_categories, grouped by context (form, model, permission, automatic). Use plain words, not category ids. -->

**Information you give us:** {{form and API fields, e.g. "your name, email address and mobile number when you sign up"}}.

**Information from your device:** {{permissions and device data, e.g. "your precise location while a trip is active, if you allow it"}}.

**Information collected automatically:** {{SDK and tracker collection, e.g. "pages you visit and buttons you click, through analytics tools"}}.

## Sensitive information
<!-- OPTIONAL. IRR 34(a)(2)(a)-(b), with PH-DPA-SPI-001. Include only when inventory has a category classified as sensitive personal information (health, government IDs, biometrics, etc.). -->

{{sensitive categories, e.g. "your health history and current medications, entered in the intake form"}}. We process this information only [[TO CONFIRM: the basis, e.g. with your specific consent given before you submit it]].

## Why we use it
<!-- IRR 34(a)(2)(b): purposes, including direct marketing, profiling, or historical, statistical or scientific purposes. Source: what the code visibly does with each category. Purposes the code does not show stay placeholders. -->

- {{purpose visible in code, e.g. "to create and secure your account"}}.
- {{e.g. "to measure how the site is used (analytics)"}}.
- [[TO CONFIRM: any other purposes, including direct marketing]].

## Our basis for using it
<!-- IRR 34(a)(2)(c): basis of processing when it is not consent. Source: not in code; consent flows in inventory.consent show where consent is relied on. -->

Where we rely on your consent, we ask for it {{where, e.g. "with the optional checkbox on the sign-up form"}}, and you can withdraw it at any time (see "Your choices and rights").

For other uses, our basis is [[TO CONFIRM: basis for each non-consent purpose, e.g. "to provide the service you asked for"]].

## How we collect and process it
<!-- IRR 34(a)(2)(d): scope and method of processing. Source: collection points (forms, APIs, permissions, SDKs) and data stores in the inventory. -->

We collect your information {{methods, e.g. "through our sign-up form and mobile app"}} and store it {{e.g. "in our application database"}}. [[TO CONFIRM: hosting provider and location]].

## Who receives it
<!-- IRR 34(a)(2)(e): recipients or classes of recipients, with PH-DPA-NOTICE-003. Source: inventory.sdks and inventory.third_parties_from_review. One line per recipient: vendor, purpose, what it receives. -->

| Recipient | Why | What it receives |
|---|---|---|
| {{vendor}} | {{purpose, e.g. "product analytics"}} | {{data, e.g. "your name, email and app activity"}} |

[[TO CONFIRM: other recipients not visible in code, e.g. payment, hosting or support providers, and government agencies where required by law]].

## Transfers outside the Philippines
<!-- OPTIONAL. With PH-DPA-TRANSFER-001. Include when a recipient's region is outside the Philippines, or "not stated". Source: the region field of each SDK and the outbound hosts. -->

Some recipients process your information outside the Philippines: {{vendor and region, e.g. "Mixpanel (United States)"}}. [[TO CONFIRM: processing location for each recipient whose region the report marks "not stated"]]. [[TO CONFIRM: how you protect transferred data, e.g. contracts with each provider]].

## Cookies and similar technologies
<!-- OPTIONAL. Include when inventory.consent shows trackers, a banner or a CMP. Source: inventory.consent and tracker SDKs. -->

We use {{trackers, e.g. "Google Analytics and the Meta Pixel"}} to {{purpose}}. {{consent mechanism, e.g. "They load only after you accept them in the cookie banner."}} You can change your choice at any time {{where, e.g. "through 'Cookie settings' at the bottom of every page"}}.

## Automated decisions and profiling
<!-- OPTIONAL. IRR 34(a)(1) and 34(a)(2)(f): automated access and decision-making, with the logic involved and its consequences. Include only when the report shows scoring, profiling or automated decisions. -->

{{what is automated, e.g. "We compare your selfie with the photo on your ID to verify your identity."}} {{logic and consequence, e.g. "If the match score is low, a person reviews your application."}} [[TO CONFIRM: how to request human review]].

## How long we keep it
<!-- IRR 34(a)(2)(h): storage period. Source: retention signals (retention jobs, TTLs, deletion code). Periods not visible in code stay placeholders. -->

{{retention visible in code, e.g. "Unconfirmed sign-ups are deleted after 30 days."}} [[TO CONFIRM: retention period for each kind of data]].

## Your choices and rights
<!-- IRR 34(a)(2)(i): rights, including access, correction, objection, and the right to complain before the Commission. Source: rights signals (export, deletion, correction, unsubscribe routes). Describe the actual way to exercise each right; use placeholders where the code has none. -->

You can:

- **Access** your information and get a copy: {{how, e.g. "Settings > Download my data"}} [[TO CONFIRM: if no self-service path, how to ask]].
- **Correct** it: {{how}}.
- **Delete** it or ask us to block it: {{how}}.
- **Object** to its use, including for direct marketing or profiling, and **withdraw consent**: {{how, e.g. "use the unsubscribe link in any email"}}.

If you are concerned about how we handle your information, you can file a complaint with the National Privacy Commission.

## Children
<!-- OPTIONAL. With PH-DPA-CHILD-001. Include when the report shows the service involves children. Write a separate short, simple version for children below the standard notice. -->

[[TO CONFIRM: child-friendly version of this notice]].

## Changes to this notice
<!-- Source: not in code. -->

If we change how we use your information, we will tell you {{how, e.g. "by email and in the app"}} before the change takes effect. [[TO CONFIRM: notification method]].
