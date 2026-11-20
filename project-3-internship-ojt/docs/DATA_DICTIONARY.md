# Data Dictionary

| Entity | Field | Type | Notes |
|--------|-------|------|-------|
| User | role | enum | admin, coordinator, intern, supervisor |
| User | student_id | string | Intern student number |
| User | course | string | Degree program |
| Organization | name | string | Partner company |
| Organization | is_active | bool | Soft availability flag |
| OrganizationSite | name | string | Branch / workplace |
| Placement | required_hours | decimal | Target OJT hours |
| Placement | status | enum | pending, active, completed, terminated |
| AttendanceRecord | time_in / time_out | datetime | Shift bounds |
| AttendanceRecord | hours | decimal | Auto-calculated |
| AttendanceRecord | latitude / longitude | decimal | Optional GPS |
| AttendanceRecord | status | enum | pending, approved, rejected |
| Accomplishment | narrative | text | Daily activities |
| Accomplishment | attachment | file | Supporting evidence |
| Evaluation | *_skills ratings | int 1–5 | Competency scores |
| Evaluation | overall_rating | decimal | Mean of ratings |
| Notification | is_read | bool | Inbox state |
