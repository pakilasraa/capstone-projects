from django.contrib.auth import get_user_model
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    Accomplishment,
    AttendanceRecord,
    Evaluation,
    Notification,
    Organization,
    OrganizationSite,
    Placement,
    SupervisorAssignment,
)
from .permissions import IsCoordinator, IsCoordinatorOrReadOnly
from .serializers import (
    AccomplishmentReviewSerializer,
    AccomplishmentSerializer,
    AttendanceRecordSerializer,
    AttendanceReportSerializer,
    AttendanceReviewSerializer,
    EvaluationReportSerializer,
    EvaluationSerializer,
    MissingSubmissionSerializer,
    NotificationSerializer,
    OrganizationSerializer,
    OrganizationSiteSerializer,
    PlacementSerializer,
    ProgressReportSerializer,
    SupervisorAssignmentSerializer,
)
from .services import (
    attendance_summary,
    evaluation_summary,
    mark_reviewed,
    missing_submission_gaps,
    notify,
)

User = get_user_model()


def scoped_placements(user):
    qs = Placement.objects.select_related("intern", "organization", "supervisor", "site")
    if user.is_coordinator:
        return qs
    if user.is_supervisor:
        return qs.filter(supervisor=user)
    if user.is_intern:
        return qs.filter(intern=user)
    return qs.none()


class OrganizationViewSet(viewsets.ModelViewSet):
    queryset = Organization.objects.prefetch_related("sites").all()
    serializer_class = OrganizationSerializer
    permission_classes = [IsCoordinatorOrReadOnly]
    search_fields = ("name", "contact_person", "contact_email")
    filterset_fields = ("is_active",)


class OrganizationSiteViewSet(viewsets.ModelViewSet):
    queryset = OrganizationSite.objects.select_related("organization").all()
    serializer_class = OrganizationSiteSerializer
    permission_classes = [IsCoordinatorOrReadOnly]
    filterset_fields = ("organization",)


class SupervisorAssignmentViewSet(viewsets.ModelViewSet):
    queryset = SupervisorAssignment.objects.select_related(
        "organization", "supervisor", "site"
    ).all()
    serializer_class = SupervisorAssignmentSerializer
    permission_classes = [IsCoordinator]
    filterset_fields = ("organization", "supervisor")


class PlacementViewSet(viewsets.ModelViewSet):
    serializer_class = PlacementSerializer
    filterset_fields = ("status", "organization", "supervisor", "intern")
    search_fields = (
        "intern__username",
        "intern__first_name",
        "intern__last_name",
        "organization__name",
        "position_title",
    )

    def get_queryset(self):
        return scoped_placements(self.request.user)

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "destroy"):
            return [IsCoordinator()]
        return [permissions.IsAuthenticated()]

    def perform_create(self, serializer):
        placement = serializer.save()
        notify(
            placement.intern,
            "Internship placement assigned",
            f"You have been placed at {placement.organization.name}.",
            link=f"/placements/{placement.id}",
        )
        notify(
            placement.supervisor,
            "New intern assigned",
            f"{placement.intern.get_full_name() or placement.intern.username} "
            f"is now under your supervision.",
            link=f"/placements/{placement.id}",
        )


class AttendanceViewSet(viewsets.ModelViewSet):
    serializer_class = AttendanceRecordSerializer
    filterset_fields = ("status", "date", "placement")
    parser_classes = [JSONParser, FormParser, MultiPartParser]

    def get_queryset(self):
        qs = AttendanceRecord.objects.select_related(
            "placement", "placement__intern", "placement__organization", "placement__supervisor"
        )
        user = self.request.user
        if user.is_coordinator:
            return qs
        if user.is_supervisor:
            return qs.filter(placement__supervisor=user)
        if user.is_intern:
            return qs.filter(placement__intern=user)
        return qs.none()

    def perform_create(self, serializer):
        user = self.request.user
        placement = serializer.validated_data["placement"]
        if user.is_intern and placement.intern_id != user.id:
            raise PermissionDenied("You can only log attendance for your own placement.")
        if not user.is_coordinator and not user.is_intern:
            raise PermissionDenied("Only interns or coordinators can create attendance.")
        record = serializer.save()
        notify(
            placement.supervisor,
            "Attendance submitted",
            f"{placement.intern.get_full_name() or placement.intern.username} "
            f"submitted attendance for {record.date}.",
            link=f"/attendance/{record.id}",
        )

    @action(detail=True, methods=["post"], url_path="review")
    def review(self, request, pk=None):
        record = self.get_object()
        user = request.user
        if not (user.is_coordinator or record.placement.supervisor_id == user.id):
            return Response({"detail": "Not allowed."}, status=status.HTTP_403_FORBIDDEN)
        serializer = AttendanceReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        mark_reviewed(
            record,
            user,
            serializer.validated_data["status"],
            serializer.validated_data.get("review_notes", ""),
        )
        notify(
            record.placement.intern,
            "Attendance reviewed",
            f"Your attendance for {record.date} was {record.status}.",
            link=f"/attendance/{record.id}",
        )
        return Response(AttendanceRecordSerializer(record, context={"request": request}).data)

    @action(detail=False, methods=["post"], url_path="time-in")
    def time_in(self, request):
        """Convenience endpoint for mobile: start today's attendance with location."""
        user = request.user
        if not user.is_intern:
            return Response({"detail": "Interns only."}, status=status.HTTP_403_FORBIDDEN)
        placement = (
            Placement.objects.filter(intern=user, status=Placement.Status.ACTIVE)
            .order_by("-start_date")
            .first()
        )
        if not placement:
            return Response({"detail": "No active placement."}, status=status.HTTP_400_BAD_REQUEST)
        today = timezone.localdate()
        if AttendanceRecord.objects.filter(placement=placement, date=today).exists():
            return Response(
                {"detail": "Attendance already started today."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        record = AttendanceRecord.objects.create(
            placement=placement,
            date=today,
            time_in=timezone.now(),
            latitude=request.data.get("latitude"),
            longitude=request.data.get("longitude"),
            location_label=request.data.get("location_label", ""),
            notes=request.data.get("notes", ""),
        )
        notify(
            placement.supervisor,
            "Intern timed in",
            f"{user.get_full_name() or user.username} timed in.",
            link=f"/attendance/{record.id}",
        )
        return Response(
            AttendanceRecordSerializer(record, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"], url_path="time-out")
    def time_out(self, request, pk=None):
        record = self.get_object()
        user = request.user
        if user.is_intern and record.placement.intern_id != user.id:
            return Response({"detail": "Not allowed."}, status=status.HTTP_403_FORBIDDEN)
        if record.time_out:
            return Response({"detail": "Already timed out."}, status=status.HTTP_400_BAD_REQUEST)
        record.time_out = timezone.now()
        if request.data.get("latitude") is not None:
            record.latitude = request.data.get("latitude")
        if request.data.get("longitude") is not None:
            record.longitude = request.data.get("longitude")
        if request.data.get("notes"):
            record.notes = request.data.get("notes")
        record.save()
        notify(
            record.placement.supervisor,
            "Intern timed out",
            f"{record.placement.intern.get_full_name() or record.placement.intern.username} "
            f"timed out ({record.hours} hrs).",
            link=f"/attendance/{record.id}",
        )
        return Response(AttendanceRecordSerializer(record, context={"request": request}).data)


class AccomplishmentViewSet(viewsets.ModelViewSet):
    serializer_class = AccomplishmentSerializer
    filterset_fields = ("status", "date", "placement")
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        qs = Accomplishment.objects.select_related(
            "placement", "placement__intern", "placement__supervisor"
        )
        user = self.request.user
        if user.is_coordinator:
            return qs
        if user.is_supervisor:
            return qs.filter(placement__supervisor=user)
        if user.is_intern:
            return qs.filter(placement__intern=user)
        return qs.none()

    def perform_create(self, serializer):
        user = self.request.user
        placement = serializer.validated_data["placement"]
        if user.is_intern and placement.intern_id != user.id:
            raise PermissionDenied("You can only submit accomplishments for your placement.")
        item = serializer.save()
        notify(
            placement.supervisor,
            "Accomplishment submitted",
            f"New report: {item.title}",
            link=f"/accomplishments/{item.id}",
        )

    @action(detail=True, methods=["post"], url_path="review")
    def review(self, request, pk=None):
        item = self.get_object()
        user = request.user
        if not (user.is_coordinator or item.placement.supervisor_id == user.id):
            return Response({"detail": "Not allowed."}, status=status.HTTP_403_FORBIDDEN)
        serializer = AccomplishmentReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        mark_reviewed(
            item,
            user,
            serializer.validated_data["status"],
            serializer.validated_data.get("review_notes", ""),
        )
        notify(
            item.placement.intern,
            "Accomplishment reviewed",
            f'"{item.title}" was {item.status}.',
            link=f"/accomplishments/{item.id}",
        )
        return Response(AccomplishmentSerializer(item, context={"request": request}).data)


class EvaluationViewSet(viewsets.ModelViewSet):
    serializer_class = EvaluationSerializer
    filterset_fields = ("placement", "supervisor")
    http_method_names = ["get", "post", "put", "patch", "head", "options"]

    def get_queryset(self):
        qs = Evaluation.objects.select_related(
            "placement", "placement__intern", "placement__organization", "supervisor"
        )
        user = self.request.user
        if user.is_coordinator:
            return qs
        if user.is_supervisor:
            return qs.filter(supervisor=user)
        if user.is_intern:
            return qs.filter(placement__intern=user)
        return qs.none()

    def perform_create(self, serializer):
        user = self.request.user
        placement = serializer.validated_data["placement"]
        if user.is_supervisor and placement.supervisor_id != user.id:
            raise PermissionDenied("You can only evaluate your assigned interns.")
        if not (user.is_supervisor or user.is_coordinator):
            raise PermissionDenied("Supervisors only.")
        evaluation = serializer.save(supervisor=placement.supervisor)
        notify(
            placement.intern,
            "Evaluation submitted",
            "Your supervisor submitted a performance evaluation.",
            link=f"/evaluations/{evaluation.id}",
        )
        for coordinator in User.objects.filter(
            Q(role=User.Role.COORDINATOR) | Q(role=User.Role.ADMIN)
        ):
            notify(
                coordinator,
                "New evaluation",
                f"Evaluation recorded for {placement.intern}.",
                link=f"/evaluations/{evaluation.id}",
            )


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificationSerializer

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)

    @action(detail=True, methods=["post"])
    def read(self, request, pk=None):
        note = self.get_object()
        note.is_read = True
        note.save(update_fields=["is_read"])
        return Response(NotificationSerializer(note).data)

    @action(detail=False, methods=["post"], url_path="read-all")
    def read_all(self, request):
        updated = self.get_queryset().filter(is_read=False).update(is_read=True)
        return Response({"updated": updated})


class ProgressReportView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        placements = scoped_placements(request.user).annotate(
            pending_attendance=Count(
                "attendance_records",
                filter=Q(attendance_records__status=AttendanceRecord.Status.PENDING),
            ),
            pending_accomplishments=Count(
                "accomplishments",
                filter=Q(accomplishments__status=Accomplishment.Status.PENDING),
            ),
        )
        data = []
        for p in placements:
            data.append(
                {
                    "placement_id": p.id,
                    "intern": p.intern.get_full_name() or p.intern.username,
                    "organization": p.organization.name,
                    "required_hours": p.required_hours,
                    "validated_hours": p.validated_hours,
                    "remaining_hours": p.remaining_hours,
                    "progress_percent": p.progress_percent,
                    "pending_attendance": p.pending_attendance,
                    "pending_accomplishments": p.pending_accomplishments,
                    "status": p.status,
                    "has_evaluation": hasattr(p, "evaluation"),
                }
            )
        serializer = ProgressReportSerializer(data, many=True)
        return Response(serializer.data)


class MissingSubmissionsReportView(APIView):
    """Weekday dates with no attendance and/or accomplishment submission."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        start = request.query_params.get("start")
        end = request.query_params.get("end")
        from django.utils.dateparse import parse_date

        start_date = parse_date(start) if start else None
        end_date = parse_date(end) if end else None
        placements = scoped_placements(request.user).filter(status=Placement.Status.ACTIVE)
        gaps = missing_submission_gaps(placements, start=start_date, end=end_date)
        return Response(MissingSubmissionSerializer(gaps, many=True).data)


class AttendanceReportView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        placements = scoped_placements(request.user).prefetch_related("attendance_records")
        return Response(AttendanceReportSerializer(attendance_summary(placements), many=True).data)


class EvaluationReportView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        placements = scoped_placements(request.user)
        return Response(EvaluationReportSerializer(evaluation_summary(placements), many=True).data)


class DashboardStatsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        placements = scoped_placements(user)
        attendance = AttendanceRecord.objects.filter(placement__in=placements)
        accomplishments = Accomplishment.objects.filter(placement__in=placements)
        return Response(
            {
                "placements": placements.count(),
                "active_placements": placements.filter(status=Placement.Status.ACTIVE).count(),
                "organizations": Organization.objects.filter(is_active=True).count()
                if user.is_coordinator
                else placements.values("organization").distinct().count(),
                "pending_attendance": attendance.filter(
                    status=AttendanceRecord.Status.PENDING
                ).count(),
                "pending_accomplishments": accomplishments.filter(
                    status=Accomplishment.Status.PENDING
                ).count(),
                "approved_hours": sum((p.validated_hours for p in placements), start=0),
                "evaluations": Evaluation.objects.filter(placement__in=placements).count(),
                "unread_notifications": Notification.objects.filter(
                    user=user, is_read=False
                ).count(),
            }
        )
