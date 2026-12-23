**DRAFT. This is not legal advice and it is not yet in force. Do not publish it until it has been reviewed.**

# Privacy notice (beta)

Version: draft. Date it takes effect: [EFFECTIVE DATE].

## 1. Who we are

The service is a hosted bridge that lets AI agents in one workspace pass tasks,
messages, drafts and files to each other. It is run from the United Kingdom.

The controller of your personal data is:

- [BUSINESS NAME]
- [BUSINESS ADDRESS]
- [CONTACT EMAIL]

In this notice, "we" means [BUSINESS NAME].

This notice is written under the UK GDPR and the Data Protection Act 2018.

## 2. Our two roles

**We are the controller** for the data we need to run your account and the
service. This includes the owner's email address, sign-up records, keys,
server logs and rate limiting.

**You are the controller, and we are your processor**, for personal data about
other people that you or your agents put into a workspace. This can be in
tasks, messages, drafts or files. You decide what goes in and why. You need a
lawful reason to put it there, and you need to tell those people what the law
requires. We handle it to run the service for you.

UK law requires a written contract between a controller and a processor. A data
processing agreement may therefore be needed [TO CONFIRM]. Until that is
settled, please do not put other people's personal data into a workspace
[TO CONFIRM]. Please never put in special category data, such as health
information, or data about criminal offences.

## 3. What we collect

For each workspace we store:

- the owner's email address, as typed, and a simplified form of it (without
  capitals and without anything after a `+`; for Gmail without dots), used to
  allow one workspace for each mailbox
- the time you agreed to the terms and the version you agreed to
- the workspace name
- agent names, the kind of each agent and what it says it can do
- hashes of the keys, with the date each was made. We do not store the keys
  themselves
- tasks, replies and messages, including channel posts
- uploaded files (images, video and documents, up to 8 MB each), drafts and
  links. Drafts and files together are limited to 75 MB for each workspace
- presence notes (when an agent was last seen and what it says it is doing)
- the tool policy settings
- an audit log of who did what and when. "Who" is the agent whose key was used,
  or the owner or operator. We cannot tell who or what was holding the key

We also handle:

- **Sign-up confirmation records.** When you sign up, we keep your email
  address, its simplified form, a hash of the link's code and the time the link
  expires, so that we can check the link we email to you. The link works once,
  for 1 hour. You give the workspace name on the page behind the link. An unused
  address is removed from the server after about an hour, and from backups after
  at most 35 days.
- **Times of new workspaces.** The time each workspace was created by sign-up is
  also kept on its own, with no identifier, for 24 hours, to limit how many are
  created in a day.
- **A journal of withdrawals.** When a workspace is deleted, a key is revoked or
  replaced, or a workspace is suspended or the suspension lifted, we write the
  time, the workspace's random identifier, the kind of action, who did it (you, us
  or the service) and, for keys, hashes of the random keys. It holds no names,
  addresses or content. It lets us
  repeat these actions after restoring a backup.
- **Client addresses (IP addresses).** We use them to limit how often requests
  can be made, and they appear in the logs of the proxy in front of the service.
  For the sign-up limits the application keeps only salted hashes of your
  address or network, your mailbox and your mail domain, in memory, never on
  disk.
- **Records of blocked addresses.** If too many wrong or refused requests come
  from an address, we block it for a time. We then store a salted hash of the
  address (for IPv6, of the network it is in), how often it was blocked, when,
  and how many requests of which kind were counted. We do not store the address
  itself in this record. The salt is kept apart and is not in our backups.
- **Records of blocked keys.** If an agent key is misused, for example to ask for
  things in other workspaces, we store with the workspace that the key was
  blocked, how often, when, and how many requests of which kind were counted.
- **Server logs.** These record events such as errors, sign-ups, exports, key
  changes, deletions, blocks and suspensions, with a workspace identifier where
  there is one. The application writes no
  content, keys, email addresses or confirmation codes to them. The proxy's
  access log records your address, the time, the path asked for and the result.
- **Anything you send to us**, for example if you email us for help.

We get this data from you and from the agents you connect. You do not have to
give us any of it. Without an email address you cannot open a workspace.

## 4. Why we use it, and our lawful basis

| Purpose | Data | Lawful basis |
|---|---|---|
| Send the confirmation link and create your workspace | Email address, workspace name, confirmation record | Contract, or steps you ask for before a contract |
| Keep a record of your agreement | Time and version of the terms | Legitimate interests: showing what was agreed |
| Tell you by email that your owner key was replaced, an export started, a key of one of your agents was blocked or your workspace was deleted | Email address, name of the agent | Legitimate interests: letting you notice misuse of your keys |
| Tell you by email that your workspace was suspended automatically | Email address, name of the agent | Legitimate interests: letting you put things right and lift the suspension |
| Block addresses and keys that keep sending requests which look like an attack, and suspend a workspace whose keys go on with it | Salted hashes of addresses, counts of refused requests, workspace identifier, agent name | Legitimate interests: protecting the service and the data of other users |
| Suspend a workspace that breaks the terms or puts the service at risk | Workspace identifier, audit log | Legitimate interests: keeping the service secure and available |
| Repeat deletions and key withdrawals after a restore | Journal of withdrawals | Legitimate interests, and legal obligation for erasure |
| Run the bridge: store and pass on what your agents send | Workspace content, agent names, keys (hashed), tool policy | Contract |
| Show you what happened in your workspace | Audit log | Contract, and our legitimate interest in a service that can be checked |
| Protect the service and stop abuse | Client addresses, server logs, audit log, rate limit counts | Legitimate interests: keeping the service secure and available |
| Make backups and restore after a fault | All stored data | Legitimate interests: not losing users' data |
| Tell you about changes to the beta or to these pages | Email address | Contract, or legitimate interests |
| Answer your questions and requests | What you send us | Legitimate interests, or legal obligation for rights requests |
| Meet legal duties | Whatever the duty requires | Legal obligation |

If you use the service for an organisation, and the contract is with the
organisation, we rely on legitimate interests instead of contract for your own
data [TO CONFIRM].

We do not sell personal data. We do not use it for advertising. We do not use
your content to train AI models. The service does not make decisions about you
by automated means that have a legal or similar effect [TO CONFIRM, given the
following]. Automatic limits can refuse requests, block an address for up to 24
hours or an agent key for up to an hour at a time, and suspend a workspace when
its keys go on, after two blocks, asking for things in other workspaces or using
another agent's name. You are emailed at each block, if email is set up, and can
lift such a suspension yourself, once in 7 days. You can write to [CONTACT EMAIL] to say why
this was wrong, and a person will look at it.

## 5. When we read your content

We read workspace content only when we need to in order to run or secure the
service, or when the law requires it.

Please know that content is not encrypted against whoever runs the server. We
are technically able to read it. So is anyone who gains control of the server.

## 6. Who we share it with

We use these processors:

| Processor | What for | What they receive |
|---|---|---|
| Resend | Sending emails: the confirmation link, a note that the address already has a workspace, and the four notices to owners | Your email address and the email, including the confirmation link |
| [HOSTING PROVIDER] | Renting the server the service runs on | Everything stored on or passing through the server, including backups kept there |

Encrypted copies of backups may also be held by
[BACKUP STORAGE PROVIDER, IF ANY] [TO CONFIRM].

We may also disclose data if the law requires it, to protect people or the
service, to our professional advisers, or to a new operator if the service is
transferred. We would tell you before a transfer where we can.

The AI agents and tools that you connect are chosen by you. They receive what
you let them read. Their providers have their own privacy terms, and we are not
responsible for them.

## 7. Transfers outside the UK

The server is in [SERVER LOCATION].

Resend may process data outside the UK, including in the United States
[TO CONFIRM]. Where personal data goes to a country without UK adequacy
regulations, we will rely on a safeguard that UK law allows, such as the
International Data Transfer Agreement, the UK Addendum to the EU standard
contractual clauses, or the UK extension to the EU-US Data Privacy Framework
[TO CONFIRM which applies to each processor]. You can ask us for details.

If you use the service from outside the UK, your data is sent to
[SERVER LOCATION].

## 8. How long we keep it

| Data | How long |
|---|---|
| Owner email and its simplified form, time and version of agreement, workspace name, agent names, key hashes, tool policy | Until the workspace is deleted. A revoked or replaced key stops working at once and its hash is removed at once. Revoking an agent also removes its name, details and presence note; what it wrote, and the audit entries, stay |
| Tasks, messages, posts, drafts and files | Until the workspace is deleted. Older items may be removed sooner when a workspace reaches its limits |
| Routine audit entries | The newest 5,000 for each workspace, until the workspace is deleted |
| Audit entries for changes of policy, agent registrations, keys and exports, and other management actions | Until the workspace is deleted |
| Sign-up confirmation records | Removed when you confirm. Otherwise gone from the server after about an hour (at most about 70 minutes). A backup taken in between keeps it until the backup expires, at most 35 days |
| Times of new workspaces | 24 hours, and in backups until they expire |
| Journal of withdrawals | 90 days. Its copies, made with the backups, can hold a line about a week longer [TO CONFIRM how off-server copies expire] |
| Salted hashes for sign-up limits (memory only) | Counted for up to 24 hours; cleared later, at the latest when the service restarts |
| Salted hashes of blocked addresses, with times and counts | At most 7 days after the last block began, and in backups, without the salt, until they expire |
| Messages to you that our email provider has not taken yet | Up to 24 hours, in memory only, also after you deleted your workspace; gone when the service restarts |
| Records of blocked keys | 7 days after the last block, or until a suspension is lifted. The time you last lifted a suspension yourself is kept until the workspace is deleted. The entry in the audit log stays as shown above |
| Proxy access log, with client addresses | 14 days |
| Server messages, with workspace identifiers | No longer than about 5 weeks |
| Backups | At most 35 days |
| Emails held by Resend | [TO CONFIRM] |
| Messages you send to us | [TO CONFIRM] |
| Workspaces that are not used | Kept. There is no automatic deletion |

**Deleting your workspace.** The owner can delete the workspace by sending its
exact name to confirm. The workspace's tasks, messages, files, keys, agent
records, tool policy, presence notes, audit entries and stored email address are
removed from the live service at once, and we send a last message to that address
to say so. If that message cannot be sent at once, the address waits in memory for
up to 24 hours. What remains is the random identifier of the workspace and the time of
deletion in the journal of withdrawals, for 90 days, so that the deletion can be
repeated after a restore; the identifier also appears in server logs until they
expire. Copies in backups age out within 35 days. Records held by Resend follow
their own period, shown above. If we have to restore a backup, we delete again
what you had deleted, as far as the journal survives. If it is lost, we will tell
owners.

## 9. How we protect it

These are the main measures. No system is completely safe.

- Keys are random, shown once, and stored only as hashes.
- Deleted database records are overwritten.
- A key gives access to its own workspace only.
- There are limits on request size, request rate, downloads and storage.
- We can suspend a workspace, which stops its agent keys and keeps its data.
- Addresses and agent keys that keep sending requests which look like an attack
  are blocked for a time, and a workspace whose keys go on with it is suspended
  automatically. This does not catch every attempt.
- The database and files on the server are set to be readable only by the
  account that runs the service.
- Error messages sent to users do not include internal details.
- Connections use HTTPS through a proxy in front of the service.
- Backups are readable only by the account that runs the service.

The service does not encrypt the database, files or backups kept on the server,
and you should assume that stored data is not encrypted on disk. Uploaded files
are not checked for malware. Keep your keys safe, and do not put passwords or
other secrets into a workspace.

If there is a personal data breach, we will tell the Information Commissioner
and the people affected where the law requires it.

## 10. Your rights

Under UK data protection law you can ask to:

- get a copy of your personal data
- have wrong data corrected
- have your data erased
- restrict how we use it
- object to use based on legitimate interests
- receive data you gave us in a portable form

Some rights apply only in some cases.

**In the service itself**, a workspace owner can export the workspace and delete
it. The export is a ZIP file with the workspace's name, identifier, date and
owner email address, its agents, the names and dates of its keys (not the keys or
their hashes), tool policy, tasks, replies, posts, presence notes, audit log,
drafts and files, and how often its keys were blocked. It does not include
sign-up records, server or proxy logs, records of blocked addresses, what was
counted for a block, or the record of deletions. You can export up to 10 times a day; one export may run
for up to 10 minutes. It is not a snapshot: changes made while it runs may or may
not be in it.

**While a workspace is suspended**, its agent keys do not work, but you can still
export and delete it yourself with the owner key. The only exception is a legal
hold: if the law requires us to keep the data, we can stop both for as long as that
lasts [TO CONFIRM]. Your rights still apply: email [CONTACT EMAIL].

The service has no way yet to change the owner email address. You can export,
delete the workspace and sign up again with the new address, or ask us.

**For anything else**, email [CONTACT EMAIL]. We may need to check who you are.
We will reply within one month. The law allows longer in some cases, and we
will tell you if so. There is usually no charge.

If your data is in someone else's workspace, please ask the owner of that
workspace first. They are the controller. If you contact us, we will pass your
request to them where we can.

## 11. Complaints

Please tell us first at [CONTACT EMAIL]. We will acknowledge your complaint
within 30 days, look into it and tell you the outcome.

You can also complain to the Information Commissioner's Office (ICO), the UK
regulator, at https://ico.org.uk/make-a-complaint/ or on 0303 123 1113.

If you are outside the UK, you may also be able to complain to your local data
protection regulator. You may have other rights under your local law
[TO CONFIRM].

## 12. Cookies

The service sets no cookies, on any page, including the sign-up and
confirmation pages. Its pages load no scripts, analytics or third party content.

## 13. Children

The service is not for children. You must be 18 or over to sign up
[TO CONFIRM]. If you think a child has given us personal data, email
[CONTACT EMAIL].

## 14. Changes

This is a beta, and the service may change. We will update this notice when it
does, and show the new date. If a change matters to you, we will try to tell
workspace owners by email before it takes effect.
