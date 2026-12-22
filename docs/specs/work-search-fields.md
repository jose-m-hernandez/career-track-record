# Work-search record fields: schema spec

Status: signed by the owner, 2026-12-22. He signed revision 2 and asked for the recording date to be dropped; with it dropped, and with this line reading `Status: draft, not signed.`, the file's sha256 was f59b3c3fe85dd147d2709671a224d032c6348ec283d6054894506af0dc2031b9.
Date: 2026-12-22.
Revision: 2. Fields now come from the screen labels.

Every example in this spec is invented.

## 1. Purpose and limits

This spec proposes the fields a public schema could carry, so that a person can keep their own work-search records.

No shipped command reads or writes these fields.

The tool makes no promise that a record satisfies the agency.

## 2. Source

California EDD, UI Online, Work Search Record screens (behind login)

## 3. Questions asked before the record

These two questions are context. They are not schema fields.

- Each week the screens ask `Did you look for work?` (Yes / No).
- The detail block is gated by `Do you want to save details about the employers you contacted?` (Yes / No).

Saving details is optional.

## 4. Fields

The keys are this spec's own names, not the agency's.

| Field label | Key | Type | Shown when | Invented example |
|---|---|---|---|---|
| Date You Contacted the Employer | `contact_date` | date MM/DD/YYYY, required | always | 01/15/2030 |
| Type of Work | `work_type` | free text, required | always | accountant |
| Employer or Agency Name | `employer_name` | free text, required | always | Example Co |
| Contact Type | `contact_type` | dropdown, required | always | Online |
| What was the result of the contact? | `contact_result` | dropdown, required | always | I applied for a job. |
| Contact Name | `contact_name` | conditional | In person | A. Sample |
| Contact Email or Website | `contact_email_or_website` | conditional | Email or Online | https://example.com/jobs |
| Phone | `contact_phone` | conditional | Phone | 555-0100 |
| Mailing Address (Address 1, Address 2, City, State or Province, ZIP, Country) | `mailing_address` | conditional block | Mail | 1 Example St, Sampletown, CA 00000, USA |
| Do you want to add more employers that you contacted? | `add_more_employers` | Yes / No, required | always | No |

The Mailing Address block has these parts: Address 1, Address 2, City, State or Province, ZIP, Country.

## 5. Contact Type values

This list is inferred, not read from the dropdown. It comes from the help text of the conditional fields.

- In person
- Email
- Online
- Phone
- Mail

In this spec the field also accepts other text. This spec requires none of the conditional fields for a value outside those five.

## 6. Result values

The result field takes exactly these eight options. There is no "Other" option and no free text.

- I applied for a job.
- They haven't made a decision.
- I was hired.
- They're not hiring.
- I'm waiting for an update.
- I interviewed.
- I have an interview scheduled.
- They haven't responded.

## 7. Conditional fields

The source does not record whether the screen requires a conditional field once it is shown. This spec does not require any of them.

## 8. Not recorded

The source leaves these open:

- The Contact Type options were not read from the dropdown.
- Whether the screen requires a conditional field once it is shown was not recorded.
- No certification period was recorded.
- No retention rule was recorded.

## 9. Privacy

Records stay on the person's machine. Every example here is invented. No personal claim or case data belongs in this spec or in its fixtures.
