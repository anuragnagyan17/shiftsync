import { Dashboard } from "../components/dashboard/Dashboard.jsx";
import { Insights } from "../components/analytics/Insights.jsx";
import { Leave } from "../components/leave/Leave.jsx";
import { MyShifts } from "../components/scheduling/MyShifts.jsx";
import { Attendance } from "../components/attendance/Attendance.jsx";
import { Organizations } from "../components/organizations/Organizations.jsx";
import { Join } from "../components/organizations/Join.jsx";
import { Public } from "../components/authentication/Public.jsx";
import { Roster } from "../components/scheduling/ShiftCalendar.jsx";
import { Reports } from "../components/reports/Reports.jsx";

export const pages = {
  home: Public,
  organizations: Organizations,
  join: Join,
  login: Public,
  dashboard: Dashboard,
  attendance: Attendance,
  reports: Reports,
  "web-roster": Roster,
  "web-insights": Insights,
  "web-leave": Leave,
  "web-my-shifts": MyShifts,
};
