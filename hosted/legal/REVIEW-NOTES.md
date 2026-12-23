**DRAFT. This is not legal advice and these pages are not yet in force.**

# Review notes for the privacy notice and beta terms

For the owner and a qualified person, before anything is published.

## Placeholders to fill

| Placeholder | Where | What is needed |
|---|---|---|
| [BUSINESS NAME] | Both | Legal name. Also the company number if it is a company |
| [BUSINESS ADDRESS] | Both | Geographic address |
| [CONTACT EMAIL] | Both | A monitored address for rights requests, complaints and security reports |
| [EFFECTIVE DATE] | Both | Date each page takes effect |
| [HOSTING PROVIDER] | Privacy | Name, once the server is chosen and approved |
| [SERVER LOCATION] | Privacy | Country of the server |
| [BACKUP STORAGE PROVIDER, IF ANY] | Privacy | Name, or remove the line |
| [LIABILITY CAP] | Terms | Cap for business users |
| [NOTICE PERIOD] | Terms | Notice for ending the beta and for changes |

## Facts checked against the code and deploy files

Checked against `hosted/server.py` and `hosted/deploy/`. "Server set-up" means
the files provide for it but it can only be verified on the real server.

1. Upload limit: 8 MB per file; drafts and files together 75 MB per workspace
   (`BRIDGE_ARTIFACT_MB`). A different value means changing both pages.
2. Audit: the newest 5,000 routine entries; policy, registration and management
   entries until the workspace is deleted.
3. Cap: 50 by default (`BETA_WORKSPACE_CAP`); sign-up closes when full. The
   operator is not held to it.
4. Sign-up: the form takes an address and a tick box; the name is asked behind
   the link, with the box again. Link works once, for 1 hour. Unused address gone
   after at most about 70 minutes, at once if the email cannot be sent.
5. Stored with the workspace: address as typed, simplified form, time agreed,
   terms version.
6. Revoked or replaced key: its hash is removed from the database at once. It
   stays in the journal of withdrawals for 90 days.
7. Sign-up limits: 3 requests a day whose link is not used per IPv4 address or IPv6
   /56, 6 per wider range, 20 per block around that; 5 messages a day per mailbox (2
   from one network), 10 per mail domain; 10 an hour in all. Large mail providers are
   excepted from the domain limits.
8. Logs: proxy access log 14 days, server messages at most about 5 weeks. Server
   set-up.
9. Backups: no archive kept longer than 35 days while the daily timer runs
   (default 7 daily, so about a week on the server). Journal copies: the newest
   seven, not expired by age. Server set-up: off-server copies and provider
   snapshots must expire too.
10. Restore: the journal of withdrawals is applied to the restored database
    (`restore.md`). Without it the server refuses to start. If the whole disk is
    lost, what was withdrawn since the last copy is lost.
11. Deletion removes files and rows. What remains: id and time in the journal,
    the id in logs, and backups. Files that cannot be removed are tried again.
12. Export: contents listed in the privacy notice. It includes the owner email;
    it leaves out sign-up records, logs, the journal and key hashes.
13. HTTPS through the proxy; database, files and backups readable by the service
    account only (and the server's administrator). Server set-up.
14. No encryption of stored data by the service. Encryption by the hosting
    provider, if any, is not claimed.
15. No cookies, scripts or third party content on any page.
16. Emails sent: the confirmation link; a note that the address already has a
    workspace; to owners, when over HTTP the owner key is replaced or an export starts
    (3 a day of each per workspace) or the workspace is deleted, when an agent key is
    blocked (3, naming the agent), and when the workspace is suspended automatically
    (2). A message that the provider does not take waits up to 24 hours in memory
    with the address, also after a deletion. Commands on the server send nothing, so
    a suspension by the operator is not announced. Telling owners about changes to the pages means
    sending by hand.
17. Unused workspaces are never removed.
18. The application logs no content, keys, email addresses or confirmation codes.
    The proxy logs no query string or Authorization header. Server set-up.
19. Operator commands exist to list, suspend, unsuspend and delete a workspace,
    to replace an owner key, and to list and lift blocks. There is none to change
    an email address or to export for someone.
20. Blocking of addresses: after 20 wrong keys, links or admin tokens, or 100
    refused requests in all, within 10 minutes, for 15 minutes, then an hour, then
    24 hours each time. Stored: a salted hash of the IPv4 address or IPv6 /56,
    number, times and counts. Removed at most 7 days after the last block began.
    Backups of the database contain these rows until they expire; the salt is in
    a file that `backup.sh` does not copy. Server set-up: provider snapshots of
    the whole disk would contain both.
21. Blocking of agent keys: after 10 requests for ids of other workspaces or with
    another agent's name (30 for all keys of a workspace), or 200 that match
    nothing or go on after a refusal, within 10 minutes, for 15 minutes, then an
    hour. If the first kind goes on after two blocks, each less than 7 days after the
    one before, the workspace is suspended. A step only counts when the block before
    it is over, so this takes 75 minutes at least. Records go after 7 days, or when a
    suspension is lifted. A valid key works from a blocked address.
22. Suspension, two kinds. Automatic: agent keys stop; the owner key can list, replace
    and revoke agent keys, replace itself, export, delete, and lift the suspension
    after withdrawing the keys that led to it, once in 7 days; after that the
    operator has to. By the operator: only export and deletion are left to the owner,
    and with the word `legal-hold` nothing. Both are repeated after a restore.

## Where the code does not support more than the drafts say

- Nothing asks or checks that a person is 18 or over.
- During a legal hold the owner can neither export nor delete.
- There is no way to change an owner email address.

## For the owner to confirm

- The limit of **10 new workspaces a day** server-wide.
- The limit of **3 workspaces per mail domain** (large providers excepted), which
  holds back a team at one organisation.
- The limit of **3 new workspaces a day per network**.
- **Legal hold.** A suspension leaves the owner export and deletion, except with a
  legal hold, which bears on the rights of access, portability and erasure. Decide
  when it may be used, for how long, who decides, and what the owner is told. The
  service sends no message about it.
- **No way to change an owner email.** This bears on the right to have wrong data
  corrected.

## Decisions for the owner or a lawyer

1. **ICO registration and fee.** Most UK organisations that process personal
   data must pay the data protection fee unless exempt. Check and register.
2. **Who the controller is:** sole trader or company.
3. **Consumers or businesses.** Open sign-up lets both in. Decide whether to
   restrict to business use. This changes the liability wording, the lawful
   basis, and the duties under the Consumer Rights Act 2015 and the Consumer
   Contracts Regulations (including cancellation rights and information to give
   before a contract).
4. **Data processing agreement.** Whether one is offered, built into the terms,
   or users are told not to put in other people's personal data. UK GDPR
   Article 28 applies where we are a processor. The current drafts ask users
   not to add such data until this is settled, which limits real use.
5. **Controller and processor split,** including audit log and agent names.
6. **Processor terms.** Accept and keep the data processing terms of Resend and
   of the hosting provider. List their sub-processors.
7. **Transfer mechanism** for Resend and, if outside the UK, for the host.
   Check where Resend processes and stores data, and for how long.
8. **Lawful bases** in the privacy notice. Write a short legitimate interests
   assessment.
9. **PECR.** Confirmation and service emails are not marketing. Any marketing
   email needs its own consent or soft opt-in check. No cookies means no cookie
   banner, if that stays true.
10. **Age limit.** 18 is proposed. Decide, and whether sign-up asks for it. Also
    consider whether the Children's Code applies.
11. **Acceptance of terms.** The sign-up form and the confirmation page link both
    pages and record agreement with the version. Check that the wording and the
    tick box are enough, and publish the pages before sign-up opens.
12. **Complaints procedure.** The Data (Use and Access) Act 2025 adds a duty to
    handle data protection complaints. Confirm the current rules and dates, and
    the 30 day acknowledgement in the notice.
13. **People outside the UK.** "May be anywhere" can bring in EU GDPR (possibly
    needing an EU representative), US state laws and others. Decide whether to
    limit countries. Consider sanctions and export rules.
14. **Online Safety Act 2023.** Check whether passing content between agents in
    one workspace is in scope.
15. **Governing law** of England and Wales, and wording for consumers elsewhere.
16. **Liability cap** and whether the warranty and liability wording is fair and
    enforceable. Insurance.
17. **Charging later.** The terms say nobody is charged without agreeing.
18. **Breach and records.** Keep a record of processing and a breach plan.
    Decide whether a data protection impact assessment is needed.
19. **Automated blocking and suspension.** Decide whether an automatic suspension
    is a decision with a legal or similarly significant effect under the rules on
    automated decisions in UK GDPR, as changed by the Data (Use and Access) Act
    2025, and what has to be said and offered then. The owner is emailed at each block
    before one, and can lift the first one without a person. The drafts promise that
    a person looks at an objection: that has to be done in practice. The drafts name
    the default numbers; other settings mean changing them.
20. **Legal notices on the site** (business name, address and email), and the
    licence of the published code next to these terms.
21. **Other retention periods:** emails held by Resend, and messages people
    send to us.
22. **Reselling.** Whether the terms should forbid offering the service to
    others.
