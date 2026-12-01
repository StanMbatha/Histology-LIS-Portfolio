
# Histology Laboratory Information System (LIS)

### Laboratory Workflow Management and Digital Record Management

**Developer:** Sphesihle Zwane  
**Primary Language:** Python  
**Application Type:** Desktop Software  
**Industry:** Healthcare and Laboratory Services  
**Project Status:** Portfolio Development  

---

## 1. Project Overview

The Histology Laboratory Information System is a Python-based desktop application designed to support the management of histology laboratory workflows, digital records, administrative activities and laboratory reporting.

The project explores how software engineering and automation can improve the organisation, accessibility and management of laboratory information.

It combines graphical user interface development, database management, authentication, reporting and modular software architecture.

---

## 2. Project Objectives

- Reduce dependence on manual record management.
- Improve the organisation of laboratory information.
- Support structured histology workflows.
- Simplify laboratory report generation.
- Provide controlled access to application functionality.
- Support administrative accountability.
- Improve database management and recovery.
- Explore practical software solutions for healthcare environments.

---

## 3. Application Features

### Histology Workflow Management

The application includes components designed to support histology processes such as:

- Histology record management.
- Laboratory specimen information.
- Block colour information.
- Embedding technician identification.
- Microtomy technician identification.
- Technical scribe information.
- Structured laboratory data management.

### Authentication and User Management

- User login interface.
- Password management.
- Authentication services.
- User account management.
- User profile management.
- Session management.
- Administrative settings.

### Laboratory Reporting

- Report generation module.
- Laboratory reporting interface.
- Structured data retrieval.
- Laboratory activity reporting.
- Support for spreadsheet-based reporting workflows.

### Database Management

- Structured relational database design.
- Database connection management.
- Database repositories.
- Database schema management.
- Database field migrations.
- Application configuration management.

### Backup and Recovery

- Dedicated backup service.
- Backup management interface.
- Database recovery support.

### Audit Logging

- Audit record management.
- Application logging.
- Administrative activity monitoring.
- Audit information interface.

### Patient Lookup Architecture

The application includes a modular patient lookup architecture with a mock adapter.

This provides a foundation for testing patient lookup functionality without requiring access to live patient information systems.

---

## 4. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application development |
| SQLite | Local relational database |
| SQL | Database operations |
| Python GUI Development | Desktop user interface |
| Git | Version control |
| GitHub | Source code management |
| Visual Studio Code | Development environment |
| PowerShell | Command-line operations |
| Artificial Intelligence | Development assistance and technical problem-solving |

Additional project dependencies are listed in requirements.txt.

---

## 5. Software Architecture

The application uses a modular architecture that separates interface components, authentication, database operations and application services.

```text
+----------------------------------+
|          APPLICATION USER        |
+----------------------------------+
                 |
                 v
+----------------------------------+
|      GRAPHICAL USER INTERFACE    |
|                                  |
|  Login                           |
|  Main application                |
|  User management                 |
|  Reports                         |
|  Settings                        |
|  Audit information               |
+----------------------------------+
                 |
                 v
+----------------------------------+
|        APPLICATION MODULES       |
|                                  |
|  Authentication                  |
|  Patient lookup                  |
|  Reporting                       |
|  Session management              |
|  Backup services                 |
+----------------------------------+
                 |
                 v
+----------------------------------+
|         DATABASE REPOSITORIES    |
|                                  |
|  Histology records               |
|  User records                    |
|  Settings                       |
|  Audit records                   |
+----------------------------------+
                 |
                 v
+----------------------------------+
|          SQLITE DATABASE         |
+----------------------------------+
```

### Architecture Benefits

- Separation of responsibilities.
- Modular software development.
- Improved maintainability.
- Reusable application components.
- Structured database access.
- Easier debugging and future development.

---

## 6. Project Structure

```text
Histology-LIS-Portfolio/
|
|-- app/
|   |
|   |-- auth/
|   |-- backup/
|   |-- core/
|   |   |-- patient_lookup/
|   |
|   |-- db/
|   |   |-- repositories/
|   |   |-- connection.py
|   |   |-- schema.py
|   |   |-- migrate_add_block_fields.py
|   |
|   |-- reporting/
|   |-- ui/
|   |
|   |-- bootstrap_config.py
|   |-- dev_check.py
|   |-- logging_config.py
|   |-- session.py
|   |-- version.py
|
|-- .gitignore
|-- .gitattributes
|-- main.py
|-- requirements.txt
|-- README.md
```

### Module Responsibilities

| Module | Responsibility |
|---|---|
| auth | Authentication and password management |
| backup | Database backup services |
| core | Application models and core functionality |
| patient_lookup | Patient lookup abstraction and mock implementation |
| db | Database connections and schema management |
| repositories | Structured database operations |
| reporting | Laboratory report generation |
| ui | Graphical user interfaces |
| session | Application session management |

---

## 7. Software Engineering Principles

The project demonstrates the practical application of:

- Object-oriented programming.
- Modular application architecture.
- Separation of concerns.
- Repository design pattern.
- Database modelling.
- User interface development.
- Application configuration management.
- Exception handling.
- Software debugging.
- Incremental development.
- Version control.
- Technical documentation.

---

## 8. Installation and Development Setup

### Prerequisites

- Python
- Git
- A compatible desktop operating system

### Clone the Repository

```bash
git clone https://github.com/StanMbatha/Histology-LIS-Portfolio.git
cd Histology-LIS-Portfolio
```

Authorised access is required while the repository remains private.

### Create a Virtual Environment

```powershell
python -m venv .venv
```

### Activate the Environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### Application Entry Point

```bash
python main.py
```

This repository is a source-code portfolio edition.

Additional configuration, demonstration assets and a newly initialised database may be required before running the application.

The portfolio edition requires further setup verification.

---

## 9. Data Privacy and Confidentiality

This repository is intended to demonstrate software development capabilities without distributing confidential laboratory information.

The following files have been excluded from the portfolio edition:

- Operational patient databases.
- Database backups.
- Laboratory Excel reports.
- Application logs.
- Original configuration files.
- Administrative credential setup files.
- Laboratory branding assets.
- Previous operational Git history.
- Python virtual environments.

Only selected source code and basic development files have been included.

Any future demonstration must use fictional or synthetic patient information.

The application is not presented as a certified or production-ready clinical information system.

---

## 10. Artificial Intelligence in Software Development

Artificial intelligence was used as a development assistant throughout the project.

AI-assisted development supported:

- Application architecture planning.
- Python programming.
- Database design.
- User interface development.
- Technical research.
- Software debugging.
- Problem-solving.
- Code refinement.
- Technical documentation.

The development approach combines engineering knowledge, human decision-making and modern AI-assisted software development techniques.

Generated solutions require review, testing and validation before deployment.

---

## 11. Skills Demonstrated

### Software Development

- Python programming.
- Desktop application development.
- Object-oriented programming.
- Modular software architecture.
- User interface development.
- Software debugging.
- Application configuration.

### Database Engineering

- Relational database design.
- SQLite and SQL.
- Database repositories.
- Database schema management.
- Data migration.
- Backup and recovery.

### Application Security

- User authentication.
- Password management.
- Session management.
- Audit logging.
- Confidential data handling.
- Secure development awareness.

### Professional Skills

- Analytical thinking.
- Technical problem-solving.
- Healthcare workflow analysis.
- Engineering-based software design.
- Technical documentation.
- AI-assisted development.

---

## 12. Future Development

- Verified demonstration environment.
- Synthetic patient datasets.
- Automated software testing.
- Improved reporting and analytics.
- Enhanced user access controls.
- Advanced database management.
- Further security assessment.
- API integration.
- Multi-user application architecture.
- Improved deployment and installation processes.

---

## 13. Developer

### Sphesihle Zwane

Software Development | Electrical Engineering | Applied Artificial Intelligence

Final-year Bachelor of Engineering Technology in Electrical Engineering student at the University of Johannesburg, South Africa.

### Professional Interests

- Software engineering.
- Python development.
- Database engineering.
- Artificial intelligence.
- Application development.
- Electrical engineering.
- Automation.
- Cloud computing and security.

**GitHub:** [StanMbatha](https://github.com/StanMbatha)

---

## 14. Portfolio Notice

This project demonstrates practical experience in developing specialised software applications for real-world workflows.

The portfolio edition is maintained separately from the original operational application.

Further confidentiality, security and functionality reviews are required before public distribution or production deployment.

---

**Building practical software solutions for real-world problems.**

*Designed with engineering principles. Developed through software. Enhanced by artificial intelligence.*
