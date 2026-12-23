# Roles and What Each Can Do

> **As built through Phase 4** (signed off 2026-12-23): the platform, approvals, documents, the calendar, search, the ledger, HR, attendance, leave, timesheets, employee services, announcements, the CRM, quotations, tenders, and contracts. Later phases add their own permissions to these roles.
> **Source:** the role templates the database is seeded with, checked by `backend/app/modules/access/tests/test_templates.py`, and the permission catalogue's own descriptions. The technical reference, with every rule, is [PERMISSIONS.md](PERMISSIONS.md).

## How to Read This

- **A role is a template.** An administrator gives people roles, and can change what a role allows or make new roles from it. This page shows the templates as they are seeded.
- **Everyone has the "Employee" role too.** Each employee gets it automatically, so every role below also has [what everyone can do](#what-everyone-can-do).
- **The scope says how far a permission reaches:**

  | Scope | Reaches |
  |---|---|
  | Every company in the group | All the group's companies (the chief executive and the auditor) |
  | The whole company | Everything in the company they are working in |
  | Their branch / their department | Their branch, or their department and the departments under it |
  | Their team | Themselves, the teams they lead, and the people who report to them |
  | Their own | What they created, own, or are in charge of |

- **A narrow scope limits what they see,** and a record outside it looks as if it doesn't exist. In HR, user accounts, and the structure, changing anything needs a company-wide grant. In documents, the CRM, quotations, tenders, and contracts, a narrow grant also lets them change what it reaches.
- **Approving isn't a permission.** Each approval workflow names who decides, usually the sender's direct manager: the sales manager approves a sales engineer's quotation, and the general manager the sales manager's contract. Nobody approves something they sent or are in charge of.
- **Sensitive** marks permissions that show protected data, such as national IDs, bank accounts, costs, and margins. Some of them record each time the data is seen.
- **Two-step verification:** a role marked "required" can't do anything until its holder turns it on.
- **The server decides.** The app only hides what someone can't use; every check happens in the API.

## What Everyone Can Do

Every employee, whatever their role, can:

- **Their own account:** change their profile's contact details, language, theme, and time zone; see and end their sessions; change their password; turn on two-step verification and, on the phone, unlock with Face ID or a fingerprint.
- **Their own HR record:** read all of it, with the national ID and account numbers covered, and change their private contact details and emergency contacts.
- **Attendance:** check in and out (with the location only where the company turned that on, and only at that moment), see the days they worked and what they are planned to work, and ask for a correction or for overtime.
- **Leave:** see their balances and their history, and ask for leave.
- **Timesheets:** fill in their week and send it.
- **Employee services:** ask a department for something (a letter, equipment, and so on) and follow it.
- **Approvals:** raise requests of the company's request types and follow them; decide the approval tasks given to them, and hand their own tasks to someone else while away.
- **Read:** announcements meant for them, the calendar, the employee directory, the company's structure, and its internal documents.
- **Notifications:** receive them in the app, and by email where the company sends them.
- **Search** across everything they are allowed to see.

## At a Glance

**view** means they can only look; **act** means they can do at least one thing beyond looking (each role's section says what). "—" means nothing in that area beyond what everyone can do.

| Role | CRM | Quotations | Tenders | Contracts | Employees | Attendance | Leave | Timesheets | Finance | Documents | Users | Audit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Chief executive | view · group | view · group | act · group | view · group | view · group | view · group | view · group | view · group | view · group | view · group | view · group | view · group |
| General manager | view · company | view · company | act · company | view · company | view · company | view · company | view · company | view · company | view · company | act · company | view · company | view · company |
| Department manager | view · dept | view · dept | view · dept | view · dept | view · dept | view · dept | view · dept | view · dept | — | act · dept | view · dept | — |
| HR manager | — | — | — | — | act · company | act · company | act · company | act · company | — | act · company | act · company | view · company |
| HR officer | — | — | — | — | act · company | act · company | act · company | view · company | — | act · company | view · company | — |
| Finance manager | view · company | view · company | view · company | view · company | view · company | — | — | view · company | act · company | act · company | view · company | view · company |
| Accountant | view · company | view · company | — | view · company | — | — | — | — | act · company | act · company | — | — |
| Sales manager | act · company | act · company | act · company | act · company | — | — | — | — | — | act · company | view · company | — |
| Sales engineer | act · own | act · own | act · team | view · own | — | — | — | — | — | act · own | — | — |
| Project manager | view · company | view · company | — | view · company | — | — | — | — | — | act · own | — | — |
| Project engineer | — | — | — | — | — | — | — | — | — | act · own | — | — |
| Site engineer | — | — | — | — | — | — | — | — | — | act · own | — | — |
| Procurement manager | — | — | — | view · company | — | — | — | — | — | act · company | — | — |
| Purchasing officer | — | — | — | — | — | — | — | — | — | act · company | — | — |
| Warehouse manager | — | — | — | — | — | — | — | — | — | act · branch | — | — |
| Warehouse keeper | — | — | — | — | — | — | — | — | — | act · branch | — | — |
| Maintenance engineer | view · own | — | — | — | — | — | — | — | — | act · own | — | — |
| IT administrator | — | — | — | — | view · company | — | — | — | — | view · company | act · company | view · company |
| Auditor | view · group | view · group | view · group | view · group | view · group | view · group | view · group | view · group | view · group | view · group | view · group | view · group |

## Each Role in Full

What each role adds to [what everyone can do](#what-everyone-can-do), by area.

### Chief executive (`ceo`)

Group-wide oversight: sees across every company of the group, and publishes announcements. Approves through the workflows that name them.

**Two-step verification:** required.

**Organization structure** (every company in the group)
- View the organization structure: companies, branches, departments, teams, positions, cost centers, business locations

**User accounts** (every company in the group)
- View user accounts

**Employees (HR records)** (every company in the group)
- View employment contracts: type, dates, probation, and notice
- View the employee directory: names, positions, departments, work contacts
- View full employee records: placement, status, qualifications, certificates, experience, and skills

**Attendance** (every company in the group)
- View attendance: shifts, work schedules, who works when, and what was worked

**Leave** (every company in the group)
- See who is away, and when
- View leave: types, policies, balances, and requests, without what they are for

**Timesheets** (every company in the group)
- View the timesheets that others sent

**Announcements** (every company in the group)
- Write, publish, and withdraw announcements

**Approvals** (every company in the group)
- View approval requests and their history, within the grant's scope
- View the approval configuration: workflows with their versions and steps, request types, and forms

**Documents** (every company in the group)
- View confidential documents and folders *(sensitive)*
- View internal documents, and the folders and categories they are in

**Audit** (every company in the group)
- View the audit trail: who changed what, when, and from where *(sensitive)*

**Finance** (every company in the group)
- View the chart of accounts and what each account role stands for
- View analytic accounts
- View journal entries
- View finance: journals, fiscal years, exchange rates, partners, and the settings

**CRM** (every company in the group)
- View customers and what is in the pipeline

**Quotations** (every company in the group)
- See what quotations cost and their margins *(sensitive)*
- View quotations

**Tenders** (every company in the group)
- Hand tenders in, and write down whether they were won
- View tenders

**Contracts** (every company in the group)
- See the expected cost and margin of contracts, and the cost estimates of variations *(sensitive)*
- View contracts

### General manager (`general_manager`)

Company-wide oversight and approvals, such as contracts in the Phase 4 workflow.

**Two-step verification:** required.

**Organization structure** (the whole company)
- View the organization structure: companies, branches, departments, teams, positions, cost centers, business locations

**User accounts** (the whole company)
- View user accounts

**Roles and access** (the whole company)
- View who holds which role, and where
- View the permission catalogue
- View roles and the permissions they grant

**Employees (HR records)** (the whole company)
- View employment contracts: type, dates, probation, and notice
- View the employee directory: names, positions, departments, work contacts
- View full employee records: placement, status, qualifications, certificates, experience, and skills

**Attendance** (the whole company)
- View attendance: shifts, work schedules, who works when, and what was worked

**Leave** (the whole company)
- See who is away, and when
- View leave: types, policies, balances, and requests, without what they are for

**Timesheets** (the whole company)
- View the timesheets that others sent

**Announcements** (the whole company)
- Write, publish, and withdraw announcements

**Approvals** (the whole company)
- View approval requests and their history, within the grant's scope
- View the approval configuration: workflows with their versions and steps, request types, and forms

**Documents** (the whole company)
- View confidential documents and folders *(sensitive)*
- Upload new documents, which are then yours
- Change documents: their details, versions, owner, approval, and archiving
- View internal documents, and the folders and categories they are in

**Settings** (the whole company)
- View the organization's settings: modules, feature flags, password policy, branding, and document numbering

**Audit** (the whole company)
- View the audit trail: who changed what, when, and from where *(sensitive)*

**Finance** (the whole company)
- View the chart of accounts and what each account role stands for
- View analytic accounts
- View journal entries
- View finance: journals, fiscal years, exchange rates, partners, and the settings

**CRM** (the whole company)
- View customers and what is in the pipeline

**Quotations** (the whole company)
- See what quotations cost and their margins *(sensitive)*
- View quotations

**Tenders** (the whole company)
- Hand tenders in, and write down whether they were won
- View tenders

**Contracts** (the whole company)
- See the expected cost and margin of contracts, and the cost estimates of variations *(sensitive)*
- View contracts

### Department manager (`department_manager`)

Runs a department: sees its people, their attendance, leave, and timesheets, and approves as their direct manager.

**Two-step verification:** optional; an administrator can require it.

**Organization structure** (their department)
- View the organization structure: companies, branches, departments, teams, positions, cost centers, business locations

**User accounts** (their department)
- View user accounts

**Employees (HR records)** (their department)
- View full employee records: placement, status, qualifications, certificates, experience, and skills

**Attendance** (their department)
- View attendance: shifts, work schedules, who works when, and what was worked

**Leave** (their department)
- See who is away, and when
- View leave: types, policies, balances, and requests, without what they are for

**Timesheets** (their department)
- View the timesheets that others sent

**Announcements** (their department)
- Write, publish, and withdraw announcements

**Approvals** (their department)
- View approval requests and their history, within the grant's scope

**Documents** (their department)
- View confidential documents and folders *(sensitive)*
- Upload new documents, which are then yours
- Change documents: their details, versions, owner, approval, and archiving
- View internal documents, and the folders and categories they are in

**Calendar** (their department)
- Plan events, for the people the scope reaches

**CRM** (their department)
- View customers and what is in the pipeline

**Quotations** (their department)
- View quotations

**Tenders** (their department)
- View tenders

**Contracts** (their department)
- View contracts

### HR manager (`hr_manager`)

HR administration: the structure, employee records with their sensitive details, attendance, leave, timesheets, and employee services.

**Two-step verification:** required.

**Organization structure** (the whole company)
- Create, update, deactivate, and delete branches
- Create, update, move, and deactivate departments
- Create, update, deactivate, and delete business locations, with their coordinates
- Create, update, deactivate, and delete job positions
- Create, update, deactivate, and delete teams
- Update companies and legal entities
- View the organization structure: companies, branches, departments, teams, positions, cost centers, business locations

**User accounts** (the whole company)
- Create user accounts with an initial password
- Update user accounts: email, name, phone, language, time zone
- View user accounts

**Roles and access** (the whole company)
- View who holds which role, and where
- View the permission catalogue
- View roles and the permissions they grant

**Employees (HR records)** (the whole company)
- Add, change, and remove employees' bank accounts *(sensitive)*
- View employees' bank accounts, and see an account's number. Each time is recorded. *(sensitive)*
- Add, change, and remove employment contracts
- View employment contracts: type, dates, probation, and notice
- Create employee records
- Delete employee records that nothing refers to
- View the employee directory: names, positions, departments, work contacts
- Manage the list of employment types
- See employees' national ID numbers. Each time is recorded. *(sensitive)*
- Change employees' personal details, national ID, and emergency contacts *(sensitive)*
- View employees' personal details and emergency contacts, without the national ID number *(sensitive)*
- Manage the list of specializations and skills
- Update employee records: placement, manager, head and lead flags, status, photo, qualifications, certificates, experience, and skills
- View full employee records: placement, status, qualifications, certificates, experience, and skills

**Attendance** (the whole company)
- Set how attendance is counted: grace periods, absences, time limits, and the location rule
- Enter other people's attendance, and count their days again after a change of plan
- Set up shifts and work schedules, and say who works them
- View attendance: shifts, work schedules, who works when, and what was worked

**Leave** (the whole company)
- Give or take days of other people's leave balances *(sensitive)*
- See who is away, and when
- See what leave is for, and its documents, such as medical certificates *(sensitive)*
- Set the rules of leave: how many days, what carries over, notice, and the leave year
- Enter other people's leave, and cancel it once it is approved
- Set up the types of leave
- View leave: types, policies, balances, and requests, without what they are for

**Timesheets** (the whole company)
- Set up activity codes, and the day a timesheet week begins
- Open other people's approved timesheets again
- View the timesheets that others sent

**Employee services** (the whole company)
- Set up the services employees can ask for
- Do what employees asked for, or decline it
- View what employees asked departments for

**Announcements** (the whole company)
- Write, publish, and withdraw announcements

**Approvals** (the whole company)
- Manage other users' approval delegations
- View the approval configuration: workflows with their versions and steps, request types, and forms

**Documents** (the whole company)
- View confidential documents and folders *(sensitive)*
- Upload new documents, which are then yours
- Delete documents for good, once nothing requires keeping them
- View restricted and confidential documents and folders *(sensitive)*
- Change documents: their details, versions, owner, approval, and archiving
- View internal documents, and the folders and categories they are in

**Calendar** (the whole company)
- Plan events, for the people the scope reaches
- Change and cancel other people's events, except private meetings
- Enter and change public holidays

**Audit** (the whole company)
- View the audit trail: who changed what, when, and from where *(sensitive)*

### HR officer (`hr_officer`)

Day-to-day HR: employee records and contracts, attendance and leave records.

**Two-step verification:** required.

**Organization structure** (the whole company)
- View the organization structure: companies, branches, departments, teams, positions, cost centers, business locations

**User accounts** (the whole company)
- View user accounts

**Employees (HR records)** (the whole company)
- Add, change, and remove employment contracts
- View employment contracts: type, dates, probation, and notice
- Create employee records
- View the employee directory: names, positions, departments, work contacts
- Update employee records: placement, manager, head and lead flags, status, photo, qualifications, certificates, experience, and skills
- View full employee records: placement, status, qualifications, certificates, experience, and skills

**Attendance** (the whole company)
- Enter other people's attendance, and count their days again after a change of plan
- View attendance: shifts, work schedules, who works when, and what was worked

**Leave** (the whole company)
- See who is away, and when
- Enter other people's leave, and cancel it once it is approved
- View leave: types, policies, balances, and requests, without what they are for

**Timesheets** (the whole company)
- View the timesheets that others sent

**Employee services** (their department)
- Do what employees asked for, or decline it
- View what employees asked departments for

**Documents** (the whole company)
- Upload new documents, which are then yours
- Change documents: their details, versions, owner, approval, and archiving
- View internal documents, and the folders and categories they are in

### Finance manager (`finance_manager`)

The ledger's owner: accounts, fiscal years, posting, reversing, and locking periods. Sees sales and contract figures.

**Two-step verification:** required.

**Organization structure** (the whole company)
- Create, update, move, and deactivate cost centers
- View the organization structure: companies, branches, departments, teams, positions, cost centers, business locations

**User accounts** (the whole company)
- View user accounts

**Employees (HR records)** (the whole company)
- View the employee directory: names, positions, departments, work contacts

**Timesheets** (the whole company)
- View the timesheets that others sent

**Approvals** (the whole company)
- View the approval configuration: workflows with their versions and steps, request types, and forms

**Documents** (the whole company)
- View confidential documents and folders *(sensitive)*
- Upload new documents, which are then yours
- Change documents: their details, versions, owner, approval, and archiving
- View internal documents, and the folders and categories they are in

**Audit** (the whole company)
- View the audit trail: who changed what, when, and from where *(sensitive)*

**Finance** (the whole company)
- Manage the chart of accounts, the account roles, and the journals
- View the chart of accounts and what each account role stands for
- View analytic accounts
- Enter exchange rates to the base currency
- Create fiscal years, and delete unused ones
- Prepare manual journal entries
- Post journal entries to the ledger
- Reverse posted journal entries
- View journal entries
- Lock and unlock accounting periods *(sensitive)*
- View finance: journals, fiscal years, exchange rates, partners, and the settings

**CRM** (the whole company)
- View customers and what is in the pipeline

**Quotations** (the whole company)
- See what quotations cost and their margins *(sensitive)*
- View quotations

**Tenders** (the whole company)
- View tenders

**Contracts** (the whole company)
- See the expected cost and margin of contracts, and the cost estimates of variations *(sensitive)*
- View contracts

### Accountant (`accountant`)

Prepares and posts journal entries, and enters exchange rates.

**Two-step verification:** required.

**Organization structure** (the whole company)
- View the organization structure: companies, branches, departments, teams, positions, cost centers, business locations

**Documents** (the whole company)
- Upload new documents, which are then yours
- Change documents: their details, versions, owner, approval, and archiving
- View internal documents, and the folders and categories they are in

**Finance** (the whole company)
- View the chart of accounts and what each account role stands for
- View analytic accounts
- Enter exchange rates to the base currency
- Prepare manual journal entries
- Post journal entries to the ledger
- View journal entries
- View finance: journals, fiscal years, exchange rates, partners, and the settings

**CRM** (the whole company)
- View customers and what is in the pipeline

**Quotations** (the whole company)
- View quotations

**Contracts** (the whole company)
- View contracts

### Sales manager (`sales_manager`)

Owns the CRM, quotations, tenders, and contracts, including variations, until projects take contracts over (Phase 5).

**Two-step verification:** optional; an administrator can require it.

**Organization structure** (the whole company)
- View the organization structure: companies, branches, departments, teams, positions, cost centers, business locations

**User accounts** (the whole company)
- View user accounts

**Documents** (the whole company)
- Upload new documents, which are then yours
- Change documents: their details, versions, owner, approval, and archiving
- View internal documents, and the folders and categories they are in

**CRM** (the whole company)
- Plan calls, meetings, and follow-ups, and write down what came of them
- Add customers, leads, and opportunities
- Delete customers, leads, and opportunities
- Set up stages, segments, lead sources, and reasons for losing
- Change customers, leads, and opportunities
- View customers and what is in the pipeline

**Quotations** (the whole company)
- Prepare quotations
- Delete quotations never sent for approval
- See what quotations cost and their margins *(sensitive)*
- Change quotations, send them for approval and to the customer, and write down the customer's answer
- View quotations

**Tenders** (the whole company)
- Open tenders
- Delete open tenders entered by mistake
- Link documents to tenders and take them off
- Hand tenders in, and write down whether they were won
- Change tenders and their deadlines and offers, decline them, and write down their cancellation
- View tenders

**Contracts** (the whole company)
- Record the customer's answer to variations, which amends the contract
- Convert accepted quotations and awarded tenders into contracts
- Delete contracts never approved
- See the expected cost and margin of contracts, and the cost estimates of variations *(sensitive)*
- Change contracts, their milestones, guarantees, and documents, send them for approval, and sign, complete, or terminate them
- Raise variation orders, estimate them, and send them for approval
- View contracts

### Sales engineer (`sales_engineer`)

Works their own leads, opportunities, and quotations, and prepares their team's tenders.

**Two-step verification:** optional; an administrator can require it.

**Organization structure** (the whole company)
- View the organization structure: companies, branches, departments, teams, positions, cost centers, business locations

**Documents** (their own)
- Upload new documents, which are then yours
- Change documents: their details, versions, owner, approval, and archiving
- View internal documents, and the folders and categories they are in

**CRM** (their own)
- Plan calls, meetings, and follow-ups, and write down what came of them
- Add customers, leads, and opportunities
- Change customers, leads, and opportunities
- View customers and what is in the pipeline

**Quotations** (their own)
- Prepare quotations
- See what quotations cost and their margins *(sensitive)*
- Change quotations, send them for approval and to the customer, and write down the customer's answer
- View quotations

**Tenders** (their team)
- Open tenders
- Link documents to tenders and take them off
- Change tenders and their deadlines and offers, decline them, and write down their cancellation
- View tenders

**Contracts** (their own)
- View contracts

### Project manager (`project_manager`)

Delivers projects. Until the projects module (Phase 5), sees customers, quotations, and contracts, and plans their own events.

**Two-step verification:** optional; an administrator can require it.

**Organization structure** (the whole company)
- View the organization structure: companies, branches, departments, teams, positions, cost centers, business locations

**Documents** (their own)
- Upload new documents, which are then yours
- Change documents: their details, versions, owner, approval, and archiving
- View internal documents, and the folders and categories they are in

**Calendar** (their own)
- Plan events, for the people the scope reaches

**CRM** (the whole company)
- View customers and what is in the pipeline

**Quotations** (the whole company)
- View quotations

**Contracts** (the whole company)
- View contracts

### Project engineer (`project_engineer`)

Engineering on projects. Until Phase 5, their own documents only.

**Two-step verification:** optional; an administrator can require it.

**Organization structure** (the whole company)
- View the organization structure: companies, branches, departments, teams, positions, cost centers, business locations

**Documents** (their own)
- Upload new documents, which are then yours
- Change documents: their details, versions, owner, approval, and archiving
- View internal documents, and the folders and categories they are in

### Site engineer (`site_engineer`)

Site work, reports, and inspections. Until Phase 5, adds their own documents only.

**Two-step verification:** optional; an administrator can require it.

**Organization structure** (the whole company)
- View the organization structure: companies, branches, departments, teams, positions, cost centers, business locations

**Documents** (their own)
- Upload new documents, which are then yours
- View internal documents, and the folders and categories they are in

### Procurement manager (`procurement_manager`)

Procurement. Until Phase 6, the company's documents and contracts.

**Two-step verification:** optional; an administrator can require it.

**Organization structure** (the whole company)
- View the organization structure: companies, branches, departments, teams, positions, cost centers, business locations

**Documents** (the whole company)
- Upload new documents, which are then yours
- Change documents: their details, versions, owner, approval, and archiving
- View internal documents, and the folders and categories they are in

**Contracts** (the whole company)
- View contracts

### Purchasing officer (`purchasing_officer`)

Purchasing. Until Phase 6, the company's documents.

**Two-step verification:** optional; an administrator can require it.

**Organization structure** (the whole company)
- View the organization structure: companies, branches, departments, teams, positions, cost centers, business locations

**Documents** (the whole company)
- Upload new documents, which are then yours
- Change documents: their details, versions, owner, approval, and archiving
- View internal documents, and the folders and categories they are in

### Warehouse manager (`warehouse_manager`)

A branch's warehouse. Until Phase 6, the branch's documents.

**Two-step verification:** optional; an administrator can require it.

**Organization structure** (their branch)
- View the organization structure: companies, branches, departments, teams, positions, cost centers, business locations

**Documents** (their branch)
- Upload new documents, which are then yours
- Change documents: their details, versions, owner, approval, and archiving
- View internal documents, and the folders and categories they are in

### Warehouse keeper (`warehouse_keeper`)

Stock movements and counts. Until Phase 6, reads and adds the branch's documents.

**Two-step verification:** optional; an administrator can require it.

**Organization structure** (their branch)
- View the organization structure: companies, branches, departments, teams, positions, cost centers, business locations

**Documents** (their branch)
- Upload new documents, which are then yours
- View internal documents, and the folders and categories they are in

### Maintenance engineer (`maintenance_engineer`)

Field service. Until Phase 8, their own documents and the customers they serve.

**Two-step verification:** optional; an administrator can require it.

**Organization structure** (the whole company)
- View the organization structure: companies, branches, departments, teams, positions, cost centers, business locations

**Documents** (their own)
- Upload new documents, which are then yours
- View internal documents, and the folders and categories they are in

**CRM** (their own)
- View customers and what is in the pipeline

### IT administrator (`it_admin`)

User accounts, roles, security, settings, and notifications. Sees no HR or financial details.

**Two-step verification:** required.

**Organization structure** (the whole company)
- View the organization structure: companies, branches, departments, teams, positions, cost centers, business locations

**User accounts** (the whole company)
- Create user accounts with an initial password
- Turn off another user's two-step verification, for example after a lost phone *(sensitive)*
- End another user's sessions
- Suspend and reactivate user accounts; suspending ends their sessions
- Clear a temporary sign-in lock
- Update user accounts: email, name, phone, language, time zone
- View user accounts

**Roles and access** (the whole company)
- Assign and revoke roles, never to yourself *(sensitive)*
- View who holds which role, and where
- View the permission catalogue
- Change roles: names, two-step verification requirement, permissions
- View roles and the permissions they grant

**Employees (HR records)** (the whole company)
- View the employee directory: names, positions, departments, work contacts

**Employee services** (their department)
- Do what employees asked for, or decline it
- View what employees asked departments for

**Documents** (the whole company)
- View internal documents, and the folders and categories they are in

**Notifications** (the whole company)
- Choose which notifications the organization sends, and whether by email and push

**Settings** (the whole company)
- Change the organization's brand colours
- Turn feature flags on or off for the organization, or for every organization with a group-wide grant
- Switch optional modules on or off for the organization
- Change the organization's password, lockout, and two-step verification policy *(sensitive)*
- Change the organization's document number formats and set the next number
- View the organization's settings: modules, feature flags, password policy, branding, and document numbering

**Audit** (the whole company)
- View the sign-in history of the organization's members
- View security events: lockouts, token reuse, password, two-step verification, and role changes

### Auditor (`auditor`)

Reads nearly everything across the group, including the audit trail and sensitive HR details, and changes nothing.

**Two-step verification:** required.

**Organization structure** (every company in the group)
- View the organization structure: companies, branches, departments, teams, positions, cost centers, business locations

**User accounts** (every company in the group)
- View user accounts

**Roles and access** (every company in the group)
- View who holds which role, and where
- View the permission catalogue
- View roles and the permissions they grant

**Employees (HR records)** (every company in the group)
- View employees' bank accounts, and see an account's number. Each time is recorded. *(sensitive)*
- View employment contracts: type, dates, probation, and notice
- View the employee directory: names, positions, departments, work contacts
- See employees' national ID numbers. Each time is recorded. *(sensitive)*
- View employees' personal details and emergency contacts, without the national ID number *(sensitive)*
- View full employee records: placement, status, qualifications, certificates, experience, and skills

**Attendance** (every company in the group)
- View attendance: shifts, work schedules, who works when, and what was worked

**Leave** (every company in the group)
- See who is away, and when
- View leave: types, policies, balances, and requests, without what they are for

**Timesheets** (every company in the group)
- View the timesheets that others sent

**Employee services** (every company in the group)
- View what employees asked departments for

**Approvals** (every company in the group)
- View approval requests and their history, within the grant's scope
- View the approval configuration: workflows with their versions and steps, request types, and forms

**Documents** (every company in the group)
- View confidential documents and folders *(sensitive)*
- View restricted and confidential documents and folders *(sensitive)*
- View internal documents, and the folders and categories they are in

**Settings** (every company in the group)
- View the organization's settings: modules, feature flags, password policy, branding, and document numbering

**Audit** (every company in the group)
- View the sign-in history of the organization's members
- View security events: lockouts, token reuse, password, two-step verification, and role changes
- View the audit trail: who changed what, when, and from where *(sensitive)*

**Finance** (every company in the group)
- View the chart of accounts and what each account role stands for
- View analytic accounts
- View journal entries
- View finance: journals, fiscal years, exchange rates, partners, and the settings

**CRM** (every company in the group)
- View customers and what is in the pipeline

**Quotations** (every company in the group)
- See what quotations cost and their margins *(sensitive)*
- View quotations

**Tenders** (every company in the group)
- View tenders

**Contracts** (every company in the group)
- See the expected cost and margin of contracts, and the cost estimates of variations *(sensitive)*
- View contracts

### Super administrator (`super_admin`)

Break-glass platform administration: every permission, across every company of the group, including what no template holds, such as the working calendars, the finance settings, and the currencies. It can't be changed, its use is audited, and two-step verification is required. The first one is made on the server (`python -m app.cli bootstrap-admin`).

### Customer and supplier portals (`external_customer`, `external_supplier`)

Nothing yet. These accounts will see only their own company's records when the portals are built (Phase 9), and never margins, salaries, internal costs, or another party's data.
