from django.urls import path
from . import views

urlpatterns = [
    path("organizations/", views.OrganizationListCreateView.as_view()),
    path("organizations/<uuid:org_id>/", views.OrganizationDetailView.as_view()),
    path("organizations/<uuid:org_id>/members/", views.MemberListView.as_view()),
    path("organizations/<uuid:org_id>/invitations/", views.InvitationCreateView.as_view()),
    path("memberships/<uuid:membership_id>/", views.MembershipDetailView.as_view()),
    path("memberships/<uuid:membership_id>/accept/", views.MembershipAcceptView.as_view()),
]
