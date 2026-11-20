# Entity Relationship Overview

## Core entities

- **User** (`accounts.User`): roles `admin`, `coordinator`, `intern`, `supervisor`
- **Organization**: partner company profile
- **OrganizationSite**: office/site under an organization
- **SupervisorAssignment**: links supervisor users to organizations
- **Placement**: intern ↔ organization ↔ supervisor, with `required_hours`
- **AttendanceRecord**: daily time-in/out, GPS, hours, validation status
- **Accomplishment**: daily narrative + optional attachment, validation status
- **Evaluation**: one per placement; 1–5 competency ratings and overall average
- **Notification**: in-app alerts for assignments and reviews

## Key relationships

```
User (intern) 1──* Placement *──1 Organization
User (supervisor) 1──* Placement
Placement 1──* AttendanceRecord
Placement 1──* Accomplishment
Placement 1──1 Evaluation
Organization 1──* OrganizationSite
Organization *──* User(supervisor) via SupervisorAssignment
User 1──* Notification
```

## Progress rules

- Only **approved** attendance hours count toward `validated_hours`
- `remaining_hours = max(required_hours - validated_hours, 0)`
- Attendance is unique per `(placement, date)`
