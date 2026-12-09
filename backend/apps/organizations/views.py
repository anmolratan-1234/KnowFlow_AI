from rest_framework import generics, status
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from common.tenancy import require_membership
from . import services
from .models import Membership, Organization
from .serializers import (InvitationSerializer, MemberSerializer, MembershipUpdateSerializer,
                          MyOrganizationSerializer, OrganizationCreateSerializer, OrganizationSerializer)

ADMIN, MANAGER = Membership.Role.ADMIN, Membership.Role.MANAGER

class OrganizationListCreateView(generics.ListCreateAPIView):
    serializer_class = MyOrganizationSerializer

    def get_queryset(self):  # only the caller's own ACTIVE memberships
        if getattr(self, "swagger_fake_view", False):
            return Membership.objects.none()
        return (Membership.objects.filter(user=self.request.user, status=Membership.Status.ACTIVE)
                .select_related("organization").order_by("organization__name"))

    def create(self, request, *args, **kwargs):
        s = OrganizationCreateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        org = services.create_organization(user=request.user, **s.validated_data)
        return Response({**OrganizationSerializer(org).data, "role": ADMIN}, status=status.HTTP_201_CREATED)

class OrganizationDetailView(APIView):
    def get(self, request, org_id):
        m = require_membership(request.user, org_id)
        return Response({**OrganizationSerializer(m.organization).data, "role": m.role})

class MemberListView(generics.ListAPIView):
    serializer_class = MemberSerializer
    filterset_fields = ["role", "status"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Membership.objects.none()
        m = require_membership(self.request.user, self.kwargs["org_id"], {ADMIN, MANAGER})
        return (Membership.objects.filter(organization=m.organization)
                .select_related("user").order_by("user__email"))

class InvitationCreateView(APIView):
    def post(self, request, org_id):
        actor = require_membership(request.user, org_id, {ADMIN})
        s = InvitationSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        m = services.invite_member(actor=request.user, organization=actor.organization, **s.validated_data)
        return Response(MemberSerializer(m).data, status=status.HTTP_201_CREATED)

class MembershipDetailView(APIView):
    def _get(self, request, membership_id):
        try:
            m = Membership.objects.select_related("organization", "user").get(pk=membership_id)
        except Membership.DoesNotExist:
            raise NotFound()
        require_membership(request.user, m.organization_id, {ADMIN})  # 404 if caller is not in that org
        return m

    def patch(self, request, membership_id):
        m = self._get(request, membership_id)
        s = MembershipUpdateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        m = services.update_membership(actor=request.user, membership=m, **s.validated_data)
        return Response(MemberSerializer(m).data)

    def delete(self, request, membership_id):
        services.remove_membership(actor=request.user, membership=self._get(request, membership_id))
        return Response(status=status.HTTP_204_NO_CONTENT)

class MembershipAcceptView(APIView):
    def post(self, request, membership_id):
        try:
            m = Membership.objects.select_related("organization", "user").get(
                pk=membership_id, user=request.user, status=Membership.Status.INVITED)
        except Membership.DoesNotExist:
            raise NotFound()
        return Response(MemberSerializer(services.accept_invitation(user=request.user, membership=m)).data)
