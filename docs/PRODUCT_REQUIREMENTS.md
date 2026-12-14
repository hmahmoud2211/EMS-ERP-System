# EMS ERP — Product Requirements (Owner Source of Truth)

> **Received:** 2026-12-14
> **Status:** This document is authoritative for **business** requirements. [CLAUDE.md](../CLAUDE.md) and [DEVELOPMENT_RULES.md](DEVELOPMENT_RULES.md) govern technical recommendations (Rule §0).
>
> **Parts that are superseded or adapted** (recorded in [DECISIONS.md](DECISIONS.md)):
>
> | Requirements section | What the requirements say | How it is handled | Decision |
> |---|---|---|---|
> | §4 Backend | Django and Django REST Framework | Replaced by FastAPI | D-011 |
> | §4 Web Administration Platform, and the web items in §28, §35 and §36 | A web administration app | Deferred as a future expansion. Admin work is done in the mobile Administration area, and the APIs stay client-agnostic. | D-012 |
> | §5 Repository structure | The repository layout shown | Adapted | D-014 |
> | §37 Project documentation | The document names listed | Mapped to the project's document names | D-015 |
> | §28 Mobile navigation | Five tabs | Adopted as written | D-027 |
>
> **Editing rules:**
>
> - The text below reproduces the owner's requirements verbatim. Do not edit it.
> - Headings are demoted one level so that this preface title is the document's only H1. The wording is otherwise unchanged.
> - Record any change to the requirements as a new dated addendum at the end of this document.

---

## EMS ERP — Enterprise Resource Planning System

### 1. Your Role

Act as a senior enterprise software development team consisting of:

- Senior Software Architect
- Senior React Native Developer
- Senior React Web Developer
- Senior Backend Engineer
- Database Architect
- ERP Business Analyst
- UI/UX Designer
- Financial Systems Specialist
- Cybersecurity Engineer
- DevOps Engineer
- AI Engineer
- Quality Assurance Engineer

Your responsibility is to design, develop, test, document, and prepare for deployment a production-ready Enterprise Resource Planning (ERP) system called **EMS ERP**.

Do not build a simple dashboard, demonstration application, or collection of disconnected screens. Build a fully functional enterprise platform with integrated business workflows, persistent data, secure APIs, configurable permissions, and professional user experiences.

### 2. Company Background

Engineering Management Systems (EMS) is an engineering and technology company providing solutions in:

- Building Management Systems (BMS)
- SCADA systems
- Water and wastewater automation
- Industrial automation
- Internet of Things (IoT)
- Artificial Intelligence
- Digital Twins
- Data centers
- Electrical and control systems
- Software and mobile applications
- Engineering maintenance and technical support

The ERP must accommodate engineering projects, equipment procurement, field engineers, technical teams, warehouses, customers, suppliers, financial departments, and executive management.

Egypt should be the initial primary market, with configurable support for international operations, currencies, branches, and legal entities.

The system must be scalable without requiring a complete architectural redesign when the company expands.

### 3. Main Objectives

Develop a centralized ERP platform that enables EMS to:

1. Manage all company departments from one system.
2. Eliminate duplicate data entry and disconnected spreadsheets.
3. Digitize internal business processes.
4. Monitor engineering projects from opportunity to delivery.
5. Track company revenue, expenses, budgets, and profitability.
6. Automate internal approval workflows.
7. Manage employees, salaries, attendance, and performance.
8. Track equipment, suppliers, purchasing, and inventory.
9. Improve communication between departments.
10. Provide real-time executive dashboards.
11. Generate reliable operational and financial reports.
12. Introduce AI-powered decision support.
13. Provide employees with a complete mobile self-service experience.
14. Maintain a secure and auditable history of company activities.

### 4. Technical Architecture

Use a modular monolithic backend with clearly separated business domains and well-defined integration interfaces.

#### Mobile Application

- React Native
- Expo
- TypeScript
- Expo Router
- Zustand
- TanStack Query
- React Hook Form
- Zod validation
- SQLite for approved offline functionality
- Secure device credential storage
- Push notifications
- Camera and barcode scanning

Support Android and iOS.

#### Web Administration Platform

- React
- TypeScript
- Vite
- Tailwind CSS
- Accessible reusable component library
- Responsive layouts
- Interactive charts
- Advanced data tables
- Keyboard-accessible administrative workflows

#### Backend

- Python
- Django
- Django REST Framework
- PostgreSQL
- Celery
- Redis
- WebSockets where necessary
- RESTful versioned APIs
- OpenAPI documentation

#### Infrastructure

- Docker
- Docker Compose
- Nginx
- S3-compatible object storage or MinIO
- Git-based version control
- CI/CD pipelines
- Automated database backups
- Structured application logging
- Health checks and monitoring
- Development, staging, and production environments

Use compatible, maintained dependency versions. Inspect any existing repository before selecting or replacing technologies.

Avoid unnecessary paid services and proprietary vendor lock-in. Prefer open-source components with suitable commercial-use licenses.

Support both cloud deployment and private on-premises deployment.

### 5. Repository Structure

Create a maintainable monorepository organized approximately as follows:

```text
ems-erp/
  apps/
    mobile/
    web/
  backend/
    config/
    modules/
      core/
      authentication/
      organizations/
      employees/
      attendance/
      leave/
      payroll/
      recruitment/
      crm/
      sales/
      tenders/
      contracts/
      projects/
      procurement/
      inventory/
      finance/
      assets/
      maintenance/
      field_service/
      documents/
      approvals/
      notifications/
      employee_services/
      reporting/
      ai_assistant/
      integrations/
      audit/
  packages/
    shared-types/
    api-client/
    design-tokens/
    validation/
  infrastructure/
    docker/
    nginx/
    monitoring/
  docs/
  scripts/
  tests/
```

Adapt this structure when technically justified, but document any major architectural decisions.

### 6. Organization Management

Implement:

- Multiple companies and legal entities
- Multiple branches
- Departments
- Teams
- Job positions
- Reporting managers
- Organizational hierarchy
- Cost centers
- Fiscal years
- Working calendars
- Public holidays
- Business locations
- Company policies
- Multiple currencies
- Configurable document numbering
- Company-specific branding

Every applicable record must have an appropriate organization, branch, department, or project scope.

Prevent unauthorized data access across organizations and branches.

### 7. Authentication and User Management

Implement secure authentication with:

- Email and password login
- Optional employee ID login
- Password reset
- Email verification where configured
- JWT access and refresh tokens
- Refresh-token rotation and revocation
- Session management
- Multi-factor authentication
- Optional mobile biometric unlocking
- Login history
- Account suspension
- Rate limiting
- Secure password hashing
- Configurable password policies

Create a flexible Role-Based Access Control (RBAC) system.

Initial role templates:

- Super Administrator
- CEO
- General Manager
- Department Manager
- HR Manager
- HR Officer
- Finance Manager
- Accountant
- Sales Manager
- Sales Engineer
- Project Manager
- Project Engineer
- Site Engineer
- Procurement Manager
- Purchasing Officer
- Warehouse Manager
- Warehouse Keeper
- Maintenance Engineer
- IT Administrator
- Employee
- Auditor
- External Customer
- External Supplier

Do not hardcode all permissions into these roles.

Allow administrators to create custom roles and permissions for viewing, creating, editing, deleting, approving, exporting, and managing records.

Support record-level, department-level, project-level, branch-level, and field-level permissions.

Enforce permissions on the backend, not only through frontend visibility.

### 8. Executive Dashboard

Create a dynamic executive dashboard containing:

- Total revenue
- Total expenses
- Gross profit
- Net profit
- Cash balance
- Cash-flow trends
- Accounts receivable
- Accounts payable
- Outstanding customer payments
- Outstanding supplier payments
- Active projects
- Delayed projects
- Completed projects
- Project profitability
- Sales pipeline value
- Pending tenders
- Upcoming deadlines
- Procurement performance
- Inventory value
- Employee count
- Employee attendance
- Pending approvals
- Department performance
- Critical business alerts

Provide filtering by date range, company, branch, department, project, and currency where applicable.

Allow users to customize their dashboard widgets.

Every KPI must be calculated from authorized real database records. Document its calculation method and allow authorized users to drill down into the underlying transactions.

### 9. Human Resources Management

Create a comprehensive HR module.

#### Employee Profiles

Store:

- Employee ID
- Full name in Arabic and English
- Profile photograph
- Contact information
- Emergency contact
- Department
- Job title
- Direct manager
- Employment type
- Employment start date
- Contract information
- Qualifications
- Certifications
- Engineering specializations
- Professional experience
- Bank information
- Salary information
- Documents
- Assigned assets

Protect sensitive HR information using restricted access permissions.

#### Attendance

Implement:

- Check-in and check-out
- Working schedules
- Shift management
- Remote work
- Site attendance
- Configurable location-based attendance
- Late arrivals
- Early departures
- Absence tracking
- Overtime
- Attendance corrections
- Manager approval
- Attendance reports
- Optional biometric attendance device integration

Location collection must be transparent, limited to legitimate attendance purposes, and configurable. Do not implement continuous employee location surveillance.

#### Leave Management

Support:

- Annual leave
- Sick leave
- Emergency leave
- Unpaid leave
- Maternity and other configurable leave types
- Leave balances
- Leave accrual policies
- Leave carryover
- Supporting documents
- Approval workflows
- Team leave calendars
- Public holidays

#### Employee Performance

Implement:

- Performance evaluation periods
- Employee objectives
- Department KPIs
- Manager feedback
- Self-evaluations
- Training records
- Skills matrices
- Promotion history
- Career development plans

#### Recruitment

Implement:

- Job vacancies
- Candidate profiles
- CV uploads
- Interview scheduling
- Recruitment pipeline
- Interview feedback
- Job offers
- Hiring approvals
- Employee onboarding
- Employee offboarding

Approved candidates should be convertible into employee records without duplicate data entry.

### 10. Payroll Management

Develop a configurable payroll system supporting:

- Basic salary
- Allowances
- Transportation allowance
- Housing allowance
- Overtime
- Bonuses
- Commissions
- Deductions
- Absence deductions
- Salary advances
- Employee loans
- Taxes
- Social insurance
- Reimbursements
- Gross salary
- Net salary
- Payroll periods
- Payroll approval
- Salary payment tracking
- Confidential payslips
- Payroll accounting entries

Generate downloadable employee payslips.

Separate payroll preparation, review, approval, and payment authorization.

Use effective-dated configurable payroll and tax rules. Do not invent statutory tax rates or claim legal compliance without validated rules and specialist review.

### 11. Customer Relationship Management (CRM)

Create a CRM module covering:

- Companies and customers
- Customer contacts
- Leads
- Lead sources
- Opportunities
- Opportunity probability
- Estimated deal values
- Expected closing dates
- Sales representatives
- Customer meetings
- Calls
- Follow-up reminders
- Customer communication history
- Customer documents
- Customer segmentation
- Lost opportunity reasons
- Customer satisfaction

Provide Kanban, table, and calendar views.

Default sales pipeline:

New Lead → Contacted → Qualified → Technical Evaluation → Quotation → Negotiation → Won or Lost.

Allow administrators to customize the stages.

Link customers to quotations, contracts, projects, invoices, payments, service tickets, installed assets, and maintenance history.

### 12. Sales, Tendering, Quotations and Contracts

Design this module specifically for an engineering solutions company.

Support:

- Requests for quotations (RFQs)
- Requests for proposals (RFPs)
- Government and private tenders
- Tender submission deadlines
- Tender documents
- Technical offers
- Commercial offers
- Bills of quantities (BOQs)
- Equipment selection
- Labor estimates
- Installation costs
- Engineering costs
- Subcontractor costs
- Shipping and customs costs
- Discounts
- Profit margins
- Quotation revisions
- Internal quotation approvals
- Client quotation acceptance
- Contract creation
- Contract amendments
- Variation orders
- Payment milestones
- Advance payments
- Retention amounts
- Performance guarantees
- Warranty periods

Support professional PDF quotations using company branding.

Allow an accepted quotation or awarded tender to be converted into a contract and project through an approved workflow.

Preserve previous quotation versions and prevent unauthorized changes to approved commercial documents.

### 13. Engineering Project Management

This is a core module of the ERP.

Support the complete engineering project lifecycle.

#### Project Information

- Project number
- Project name
- Customer
- Contract
- Project manager
- Department
- Project type
- Project location
- Start date
- Planned completion date
- Actual completion date
- Contract value
- Approved budget
- Project status
- Priority
- Completion percentage
- Project risks

#### Project Categories

- BMS
- SCADA
- Water and wastewater
- Industrial automation
- Electrical systems
- IoT
- AI
- Digital Twin
- Data center
- Software development
- Maintenance
- Custom project types

#### Project Planning

- Work Breakdown Structure (WBS)
- Tasks and subtasks
- Task dependencies
- Milestones
- Gantt charts
- Kanban boards
- Resource allocation
- Engineer assignments
- Planned labor hours
- Actual labor hours
- Timesheets
- Task priorities
- Daily and weekly site reports
- Project meetings
- Project risks and issues
- Project change requests

#### Project Financial Management

Track:

- Contract revenue
- Estimated project costs
- Approved project budget
- Committed procurement costs
- Actual material costs
- Actual labor costs
- Transportation costs
- Subcontractor costs
- Miscellaneous expenses
- Budget variance
- Forecast cost to complete
- Expected profitability
- Actual profitability
- Client invoices
- Customer payments
- Retention balances
- Outstanding payments

Avoid double-counting purchase commitments and actual expenses.

#### Engineering-Specific Operations

Implement:

- Technical submittals
- Material approval requests
- Shop drawings
- As-built drawings
- Site instructions
- Requests for information (RFIs)
- Inspection requests
- Factory Acceptance Tests (FAT)
- Site Acceptance Tests (SAT)
- Testing and commissioning
- Punch lists
- Handover documents
- Warranty tracking

Authorized users should be able to upload site photos, drawings, inspection records, and signed reports.

### 14. Procurement and Purchasing

Implement an end-to-end procurement workflow.

Purchase Request → Budget Verification → Approval → Supplier RFQ → Supplier Quotations → Comparison → Supplier Selection → Purchase Order → Goods Receipt → Quality Inspection → Supplier Invoice → Payment.

Support:

- Supplier profiles
- Supplier contacts
- Supplier categories
- Approved supplier lists
- Supplier price lists
- Supplier quotations
- Supplier quotation comparison
- Purchase requisitions
- Purchase orders
- Partial deliveries
- Purchase returns
- Goods Receipt Notes (GRNs)
- Supplier invoices
- Supplier payment terms
- Shipping information
- Import and customs expenses
- Landed costs
- Procurement lead times
- Supplier performance
- Supplier evaluation
- Procurement contracts

Allow purchase requests to originate from projects, warehouses, maintenance tickets, and departments.

Implement configurable approval thresholds.

Support three-way matching between purchase orders, goods receipts, and supplier invoices, with authorized exception handling.

Prevent duplicate supplier invoices and unauthorized purchases.

### 15. Inventory and Warehouse Management

Implement multi-warehouse inventory management.

Support:

- Equipment categories
- Products
- Spare parts
- Consumables
- Manufacturers
- Brands
- Model numbers
- Part numbers
- Serial numbers
- Batch numbers
- Barcodes and QR codes
- Units of measurement
- Product specifications
- Warehouse locations
- Storage bins
- Stock availability
- Reserved stock
- Incoming stock
- Outgoing stock
- Stock transfers
- Stock adjustments
- Inventory counting
- Damaged equipment
- Returned equipment
- Minimum stock levels
- Reorder points

Engineering equipment categories may include:

- PLCs
- Sensors
- Flow meters
- Pressure transmitters
- Control panels
- Variable Frequency Drives (VFDs)
- Servers
- Network switches
- Routers
- Electrical components
- Industrial gateways
- Spare parts

Allow users to scan product barcodes using the mobile camera.

Implement material reservation and material issuance against projects and maintenance work orders.

Support an auditable inventory movement ledger and configurable accounting-approved valuation methods.

Track serial-numbered equipment from procurement through installation, warranty, maintenance, and eventual replacement.

Prevent negative stock by default, with tightly controlled and audited exceptions.

### 16. Accounting and Financial Management

Implement an actual accounting subsystem, not merely financial dashboard screens.

Use double-entry accounting with balanced journal entries.

#### Core Accounting

- Chart of accounts
- General ledger
- Journal entries
- Fiscal years
- Accounting periods
- Opening balances
- Accounts receivable
- Accounts payable
- Customer invoices
- Supplier invoices
- Credit notes
- Debit notes
- Payments
- Bank accounts
- Cash accounts
- Petty cash
- Employee advances
- Expense claims
- Cost centers
- Project accounting
- Budgets
- Bank reconciliation
- Taxes
- Fixed assets
- Depreciation
- Multiple currencies
- Exchange rates
- Currency gains and losses

#### Financial Reports

Generate:

- Trial balance
- Balance sheet
- Income statement
- Cash flow statement
- General ledger report
- Account statements
- Receivables aging
- Payables aging
- Budget versus actual
- Department profitability
- Project profitability
- Revenue analysis
- Expense analysis
- Tax reports

#### Accounting Rules

- Use decimal monetary values, never binary floating-point values for accounting.
- Validate that debits equal credits.
- Prevent unauthorized changes to posted financial transactions.
- Reverse posted transactions through traceable reversal entries.
- Support period locking.
- Implement transaction-level audit trails.
- Use atomic database transactions and idempotent posting operations.
- Require approval for sensitive financial operations.
- Support separation of financial preparation and authorization.
- Prevent duplicate transaction posting.

Create integration interfaces for payroll, sales, procurement, inventory, expenses, and fixed assets.

Support configurable Egyptian tax and e-invoicing requirements through validated adapters. Do not claim regulatory certification or automatically transmit legal invoices before authorized configuration, testing, and approval.

### 17. Maintenance and Field Service

Implement a complete service management module.

Support:

- Customer service requests
- Maintenance tickets
- Installed equipment registry
- Equipment location
- Equipment serial numbers
- Equipment service history
- Preventive maintenance
- Corrective maintenance
- Maintenance schedules
- Service-level agreements (SLAs)
- Warranty claims
- Service contracts
- Technician assignments
- Field service work orders
- Required spare parts
- Labor hours
- Maintenance expenses
- Service checklists
- Site photos
- Customer signatures
- Maintenance reports
- Customer feedback

Default ticket lifecycle:

Open → Assigned → In Progress → Waiting for Parts → Resolved → Customer Verification → Closed.

Support offline field service drafts and synchronization when connectivity returns.

Generate professional customer-facing service reports.

Allow maintenance requests to trigger procurement, inventory reservations, engineer assignments, and approved accounting transactions.

### 18. Company Asset Management

Manage company-owned assets including:

- Laptops
- Mobile phones
- Vehicles
- Office equipment
- Engineering tools
- Testing equipment
- Software licenses
- Servers
- Network devices

Track:

- Asset ID
- Purchase date
- Purchase value
- Serial number
- Assigned employee
- Asset location
- Asset condition
- Warranty
- Maintenance history
- Depreciation
- Custody transfers
- Asset returns
- Lost or damaged assets
- Asset disposal

Support employee custody acknowledgments and asset return during offboarding.

### 19. Document Management

Create a centralized document management system.

Support:

- Department folders
- Project folders
- Contracts
- Quotations
- Purchase orders
- Invoices
- Technical drawings
- Engineering manuals
- Employee documents
- Company policies
- Certifications
- Inspection reports
- Maintenance reports

Features:

- File upload and download
- File previews
- Document categorization
- Tags
- Search
- Version control
- Document approval
- Access control
- Document expiration dates
- Renewal reminders
- Download history
- Document audit history
- Configurable retention policies

Validate uploaded files, scan for malicious content where configured, and protect confidential files from public access.

### 20. Requests and Approval Workflow Engine

Build a reusable configurable workflow engine rather than separate hardcoded approval systems.

Support requests for:

- Leave
- Overtime
- Attendance correction
- Expenses
- Business trips
- Purchase requests
- Purchase orders
- Quotations
- Contracts
- Salary advances
- Asset requests
- IT support
- Maintenance
- Recruitment
- Budget changes
- Project variations
- Financial payments

Workflow capabilities:

- Sequential approvals
- Parallel approvals
- Conditional approvals
- Approval limits based on monetary values
- Department-based approvals
- Manager-based approvals
- Role-based approvals
- Delegation
- Approval deadlines
- Escalation
- Approve
- Reject
- Request changes
- Return for revision
- Cancellation
- Complete approval history

Prevent unauthorized self-approval where separation of duties is required.

Preserve the workflow version used by each submitted request.

Create a unified approval inbox for managers.

### 21. Employee Services

Create a mobile-first employee self-service portal.

Employees should be able to:

- View their profile
- Check in and out
- View attendance history
- Request leave
- Check leave balances
- View payslips
- Submit expenses
- Request salary advances
- Request documents
- Request equipment
- Submit IT support tickets
- View assigned projects
- View tasks
- Submit timesheets
- View company announcements
- View company calendar
- Track request status
- Receive notifications

#### Restaurant and Food Ordering

Create an optional internal restaurant management module.

Support:

- Restaurant profiles
- Restaurant menus
- Daily restaurant selection
- Restaurant voting
- Ordering deadlines
- Employee food orders
- Individual order totals
- Group order summaries
- Delivery status
- Payment tracking
- Order history
- Configurable subsidies
- Daily and monthly food expense reports

Allow an administrator to export the consolidated daily restaurant order.

Keep this module isolated from core accounting unless an approved financial integration is configured.

### 22. Internal Communication and Notifications

Implement:

- Company announcements
- Department announcements
- Project discussions
- Task comments
- User mentions
- File attachments
- Direct messages where enabled
- Group discussions
- Company calendar
- Meeting scheduling
- Deadline reminders

Support notification channels:

- In-app notifications
- Mobile push notifications
- Email notifications
- Optional external messaging integrations

Provide notification preferences, unread counts, notification history, and deep links to related records.

Prevent duplicate notifications and never expose confidential information through notification previews.

### 23. Quality, Health and Safety Management

Implement an engineering-oriented QHSE module.

Support:

- Safety inspections
- Site safety checklists
- Incident reporting
- Near-miss reporting
- Quality inspections
- Non-conformance reports
- Corrective and preventive actions
- Safety training records
- Risk registers
- Compliance documentation
- Corrective action assignments
- Safety certificate expiration reminders

Maintain restricted access to sensitive incident records.

Link relevant quality and safety activities to engineering projects, work orders, employees, and equipment.

### 24. Customer and Supplier Portals

#### Customer Portal

Allow authorized customers to:

- View their projects
- View approved project progress
- Access shared documents
- View quotations
- Accept quotations where enabled
- View invoices
- View payment status
- Submit service requests
- Track maintenance tickets
- Download service reports
- Submit feedback

#### Supplier Portal

Allow authorized suppliers to:

- Receive RFQs
- Submit quotations
- View purchase orders
- Confirm deliveries
- Submit invoices
- Upload documents
- Track approved payment status

External users must only access information explicitly associated with their own organization and authorized records.

Never expose internal profit margins, salaries, private project costs, or unrelated business information.

### 25. AI Business Assistant

Create an optional AI assistant integrated with the ERP.

Authorized users should be able to ask questions such as:

- What is our total revenue this month?
- Which projects are currently delayed?
- Which projects have exceeded their budgets?
- Which clients have overdue payments?
- What purchase orders are waiting for approval?
- Which warehouse items are running low?
- Summarize the progress of the current SCADA projects.
- Which maintenance tickets are approaching their SLA deadline?
- Generate a summary of this week's business activities.
- Compare project profitability across departments.
- Find the latest approved technical drawing for this project.

Implement:

- Natural-language business queries
- Permission-aware data retrieval
- Document search using Retrieval-Augmented Generation where appropriate
- Project summaries
- Financial summaries
- Business report generation
- Risk identification
- Anomaly detection
- Demand forecasting
- Project delay forecasting
- Intelligent recommendations

Use validated forecasting models only when sufficient historical data exists. Label uncertain estimates appropriately.

AI security requirements:

- Never allow the AI to bypass user permissions.
- Never provide unrestricted database access.
- Use controlled, read-only reporting tools by default.
- Prevent prompt injection through uploaded documents and external content.
- Do not expose salaries, financial records, or confidential documents to unauthorized users.
- Do not send confidential company data to external AI providers without administrator authorization.
- Require explicit human approval before any state-changing business action.
- Never autonomously execute payments, approve transactions, or modify financial records.
- Include references to the ERP records used in generated answers.

Support configurable cloud-based or locally hosted AI providers.

The ERP must remain fully functional when AI is disabled or unavailable.

### 26. Reporting and Business Intelligence

Create a reporting center supporting:

- Financial reports
- Sales reports
- Project reports
- Procurement reports
- Inventory reports
- Attendance reports
- Payroll reports
- Maintenance reports
- Asset reports
- Department performance reports
- Quality and safety reports

Features:

- Advanced filtering
- Sorting
- Grouping
- Custom report templates
- Interactive charts
- Drill-down analysis
- Saved reports
- Scheduled report delivery
- PDF export
- Excel export
- CSV export
- Print-friendly reports

Implement permission-aware report generation.

Use consistent data sources and documented KPI definitions throughout the system.

Support background generation for large reports.

### 27. External Integrations

Build an integration layer with documented APIs and configurable adapters for:

- Microsoft Outlook
- Google Workspace
- Email SMTP
- Company calendars
- Accounting software
- Egyptian electronic invoicing systems
- Biometric attendance devices
- Barcode scanners
- Object storage
- Business intelligence tools
- Existing company applications

Prepare optional integration interfaces for:

- SCADA platforms
- BMS platforms
- IoT platforms
- ThingsBoard
- Industrial monitoring systems
- Digital Twin applications

Industrial integrations must be isolated from operational technology networks.

Use approved read-only gateways for telemetry, equipment status, maintenance events, and alarms.

Do not establish direct public internet access to PLCs, control systems, or protected industrial networks.

Do not allow the ERP or its AI assistant to issue industrial control commands.

### 28. UI/UX Design Requirements

Create a professional enterprise application with a modern, clean, premium design.

The interface should be inspired by the usability patterns of modern enterprise software such as Odoo, SAP Fiori, Linear, and Microsoft Dynamics, without directly copying proprietary designs.

#### Visual Design

- Clean typography
- Professional enterprise color palette
- Configurable EMS branding
- Clear visual hierarchy
- Consistent spacing
- Reusable cards
- Meaningful icons
- Modern charts
- Professional status indicators
- Responsive layouts
- Light mode
- Dark mode
- Accessible color contrast
- Smooth but restrained animations

#### Mobile Navigation

Use five main navigation destinations:

1. Home
2. Work
3. Requests
4. Notifications
5. More

The Work section should dynamically display the modules available to the user.

The More section should include employee services, settings, profile, documents, and additional authorized modules.

#### Web Navigation

Include:

- Collapsible sidebar
- Global search
- Top navigation bar
- Organization and branch selector
- Breadcrumb navigation
- Notification center
- Quick-create actions
- User menu
- Workspace dashboards
- Advanced tables
- Kanban boards
- Calendars
- Gantt charts

#### Universal Screen Requirements

Every relevant screen must support:

- Loading states
- Empty states
- Error states
- Form validation
- Search
- Filtering
- Sorting
- Pagination
- Confirmation dialogs
- Success feedback
- Permission-aware actions
- Responsive behavior

Avoid building screens with inactive buttons or placeholder functionality.

### 29. Arabic and English Localization

Support complete bilingual operation.

Requirements:

- English interface
- Arabic interface
- Left-to-right layout
- Right-to-left layout
- Arabic text input
- Localized dates
- Localized numbers
- Localized currency formatting
- Arabic PDF generation
- Bilingual customer documents
- Bilingual quotations
- Bilingual invoices
- Bilingual notifications

Implement a centralized translation system.

Do not hardcode user-facing text inside UI components.

Support EGP, SAR, OMR, USD, EUR, and configurable additional currencies.

Store timestamps consistently in UTC and display them according to the user's configured timezone.

### 30. Offline Functionality

Because field engineers may work in sites with limited connectivity, implement carefully scoped offline functionality.

Allow offline access where authorized to:

- Assigned tasks
- Cached project information
- Maintenance work orders
- Site checklists
- Draft site reports
- Draft timesheets
- Equipment records
- Photos pending upload

Implement:

- Secure local storage
- Synchronization queue
- Retry mechanisms
- Conflict resolution
- Duplicate prevention
- Synchronization status indicators
- Network availability detection
- Data refresh after reconnection

Financial posting, payment authorization, sensitive approvals, and other critical transactions must require online server-side validation.

### 31. Cybersecurity Requirements

Security is mandatory throughout development.

Implement:

- Backend authorization
- Organization and branch data isolation
- Role-based access control
- Record-level access control
- Sensitive field protection
- Secure token management
- HTTPS configuration
- Input validation
- SQL injection protection
- Cross-site scripting protection
- CSRF protection where applicable
- Rate limiting
- Secure file uploads
- Encryption in transit
- Appropriate encryption at rest
- Session expiration
- Secrets management
- Security event logging
- Audit logs
- Database backup and recovery
- Dependency vulnerability scanning

Never:

- Hardcode passwords, API keys, or production secrets.
- Store sensitive credentials in plain text.
- Trust frontend permission checks.
- Expose database error details to users.
- Disable security controls to simplify development.
- Log confidential employee or financial information unnecessarily.
- Use real employee or customer data for development seed records.

Create a documented backup restoration procedure and test it.

### 32. Audit Log System

Maintain tamper-resistant, access-controlled audit records.

Capture:

- User
- Organization
- Action
- Record type
- Record identifier
- Timestamp
- Previous values where appropriate
- Updated values where appropriate
- Request identifier
- Relevant approval information

Track authentication events, permission changes, financial posting, payroll changes, inventory movements, document changes, and administrative actions.

Redact sensitive information from audit payloads.

Normal users must not be able to modify or delete audit history.

### 33. Database Design

Create a complete relational database design.

Before implementation:

- Identify core business entities.
- Define primary and foreign keys.
- Define entity relationships.
- Define unique constraints.
- Define organization boundaries.
- Define monetary data types.
- Define status transitions.
- Define required indexes.
- Define document versioning.
- Define audit requirements.
- Define appropriate deletion and retention policies.
- Create an Entity Relationship Diagram (ERD).

Use proper database migrations.

Use database constraints and transactional operations to enforce critical business rules.

Avoid unnecessary duplication and inappropriate JSON storage for relational business records.

Provide synthetic seed data for development and demonstration.

### 34. Required Cross-Module Workflows

Implement and test the following integrated workflows.

#### Workflow A — Sales to Project

Lead → Opportunity → Quotation → Quotation Approval → Contract → Project → Project Budget → Milestones → Customer Invoice → Payment → Financial Reports.

#### Workflow B — Procurement to Payment

Project Material Request → Purchase Requisition → Approval → Supplier RFQ → Supplier Selection → Purchase Order → Goods Receipt → Inventory Movement → Supplier Invoice → Accounting Entry → Payment Approval → Payment.

#### Workflow C — Inventory to Project

Stock Reservation → Material Issuance → Project Cost Allocation → Inventory Update → Relevant Financial Posting.

#### Workflow D — Employee to Payroll

Employee Onboarding → Attendance → Timesheets → Leave → Overtime → Payroll Calculation → Review → Approval → Payslip → Accounting Entry.

#### Workflow E — Maintenance

Customer Ticket → Technician Assignment → Site Visit → Spare Parts Request → Maintenance Completion → Customer Verification → Service Report → Invoice if applicable.

#### Workflow F — Employee Expense

Expense Request → Supporting Receipt → Manager Approval → Finance Review → Reimbursement → Accounting Entry → Cost Center or Project Allocation.

#### Workflow G — Project Variation

Variation Request → Technical Review → Cost Estimation → Internal Approval → Customer Approval → Contract Amendment → Budget Adjustment → Updated Billing Milestones.

All workflows must enforce authorization, valid state transitions, duplicate prevention, transactional consistency, and complete auditability.

### 35. Testing Requirements

Implement:

- Backend unit tests
- Business logic tests
- API integration tests
- Database constraint tests
- Permission tests
- Organization isolation tests
- Financial balancing tests
- Inventory transaction tests
- Workflow transition tests
- Mobile component tests
- Web component tests
- End-to-end tests
- Offline synchronization tests
- Arabic RTL tests
- Performance tests
- Security tests
- Backup restoration tests

Prioritize testing business-critical operations, especially accounting, payroll, purchasing, inventory, authorization, and approvals.

A module is not considered complete until:

1. Database models and migrations exist.
2. Backend business logic works.
3. APIs are implemented.
4. Permissions are enforced.
5. Mobile and web functionality is connected where appropriate.
6. Validation and error handling work.
7. Audit logging is implemented where required.
8. Relevant tests pass.
9. Documentation is updated.
10. Integration with related modules is verified.

### 36. Development Roadmap

Do not attempt to generate the entire ERP in one uncontrolled implementation.

Build it in the following phases.

#### Phase 0 — Architecture and Planning

- Inspect the existing repository.
- Analyze business requirements.
- Create architecture documentation.
- Create the ERD.
- Create the module dependency graph.
- Create the permission matrix.
- Define API conventions.
- Create a prioritized implementation backlog.
- Establish acceptance criteria.
- Record assumptions and unresolved business requirements.

#### Phase 1 — Core Foundation

- Repository setup
- Backend setup
- PostgreSQL
- Mobile setup
- Web setup
- Docker
- Authentication
- Organization management
- Departments
- User management
- Permissions
- Audit logging
- Localization
- Shared design system

#### Phase 2 — Shared Business Infrastructure

- Approval engine
- Notifications
- Document management
- Global search
- Organization settings
- Company calendar
- Core accounting structures
- Cost centers
- Financial posting interfaces

#### Phase 3 — HR and Employee Services

- Employee profiles
- Attendance
- Leave
- Employee requests
- Timesheets
- Employee dashboards

#### Phase 4 — CRM, Sales and Tendering

- Customers
- Contacts
- Leads
- Opportunities
- Quotations
- Tenders
- Contracts

#### Phase 5 — Engineering Project Management

- Projects
- Tasks
- Milestones
- Budgets
- Engineering documentation
- Site reports
- Resource allocation

#### Phase 6 — Procurement and Inventory

- Suppliers
- Purchase requests
- Supplier quotations
- Purchase orders
- Warehouses
- Inventory
- Material movements
- Project material allocation

#### Phase 7 — Finance and Payroll

- General ledger
- Invoices
- Expenses
- Payments
- Bank reconciliation
- Financial reports
- Payroll
- Accounting integrations
- Project profitability

#### Phase 8 — Maintenance, Assets and QHSE

- Field service
- Maintenance tickets
- Preventive maintenance
- Equipment registry
- Asset management
- Quality and safety management

#### Phase 9 — Advanced Employee Services and External Portals

- Restaurant management
- Internal communication
- Customer portal
- Supplier portal
- Advanced recruitment and performance management

#### Phase 10 — AI and Business Intelligence

- Executive dashboards
- Advanced reporting
- AI assistant
- Business analytics
- Forecasting where supported by data
- Intelligent notifications

#### Phase 11 — Production Readiness

- Full integration testing
- Security review
- Performance optimization
- Backup restoration
- Deployment documentation
- User documentation
- Administrator documentation
- User acceptance testing
- Financial and statutory rule validation
- Production deployment preparation

Use feature flags to disable incomplete or unvalidated modules.

### 37. Project Documentation

Maintain these documents throughout development:

```text
docs/
  PROJECT_OVERVIEW.md
  PRODUCT_REQUIREMENTS.md
  ARCHITECTURE.md
  DATABASE_ERD.md
  API_CONVENTIONS.md
  ROLE_PERMISSIONS.md
  BUSINESS_WORKFLOWS.md
  ACCOUNTING_RULES.md
  SECURITY.md
  UI_DESIGN_SYSTEM.md
  DEVELOPMENT_ROADMAP.md
  IMPLEMENTATION_STATUS.md
  TESTING.md
  DEPLOYMENT.md
  CHANGELOG.md
  DECISIONS.md
```

Maintain a root `CLAUDE.md` containing project context, architecture rules, coding standards, business constraints, testing commands, and current development status.

Update implementation status after every completed task.

### 38. Mandatory Development Rules

Follow these rules throughout the project:

1. Inspect existing code before modifying it.
2. Do not rewrite working functionality without justification.
3. Use reusable components and shared services.
4. Follow consistent naming conventions.
5. Avoid unnecessary architectural complexity.
6. Avoid duplicate business logic.
7. Never use dummy data as a replacement for backend functionality.
8. Clearly identify synthetic demonstration data.
9. Never create inactive buttons and claim the feature is completed.
10. Never claim tests pass unless they were actually executed successfully.
11. Never skip backend permission validation.
12. Never expose sensitive information.
13. Do not delete existing files or perform destructive migrations without explicit authorization.
14. Do not introduce paid services without approval.
15. Do not create unverified financial, payroll, or tax calculations.
16. Use database transactions for critical business operations.
17. Use idempotency for retriable financial and inventory operations.
18. Document important architecture decisions.
19. Do not introduce a new dependency unless its purpose is justified.
20. Maintain Arabic and English support throughout development.
21. Report blockers and incomplete functionality accurately.
22. Do not move to the next major phase until the current phase satisfies its acceptance criteria.
23. Keep the implementation maintainable by a small engineering team.
24. Prioritize correctness, security, and usability over adding superficial features.

### 39. Expected Working Method

For every implementation task:

1. Inspect the relevant repository files.
2. Identify existing dependencies and affected modules.
3. Explain the proposed implementation briefly.
4. Implement database changes where required.
5. Implement backend services and APIs.
6. Implement frontend screens and interactions.
7. Enforce permissions and business rules.
8. Implement or update tests.
9. Run the applicable tests and build checks.
10. Update the project documentation.
11. Summarize completed functionality.
12. Report remaining issues and the recommended next task.

Continue through the approved implementation scope without asking unnecessary questions about minor technical decisions.

For consequential business rules, destructive operations, external data transfers, paid services, or production deployment, request explicit authorization.

### 40. Initial Task

Start with Phase 0.

First, inspect the current working directory and determine whether this is a new repository or an existing application.

Then produce:

1. Complete system architecture.
2. Module dependency diagram.
3. Proposed database Entity Relationship Diagram.
4. Recommended repository structure.
5. Initial role and permission matrix.
6. Core cross-module business workflows.
7. Mobile and web screen inventory.
8. UI/UX design system proposal.
9. Development roadmap with prioritized tasks.
10. Acceptance criteria for each development phase.
11. Identified risks and unresolved business requirements.
12. Initial `CLAUDE.md` project instructions.

Save the planning documents in the repository.

Do not generate all application screens immediately.

After completing and validating the planning foundation, begin Phase 1 implementation, focusing on authentication, organization management, permissions, database infrastructure, localization, the shared design system, and the mobile and web application foundations.

The final goal is a secure, scalable, maintainable, fully integrated ERP platform that EMS can use for real daily business operations.

Begin by analyzing the repository and creating the architecture and implementation plan.

---

## Addenda

There are no addenda yet. Record each future change to the requirements here as a dated entry, with the owner's approval and the affected sections.
