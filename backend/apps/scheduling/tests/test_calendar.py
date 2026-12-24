from apps.models import Organization, Role, ShiftAssignment
from apps.dashboard.tests.test_pages import PageTestBase, WEEK


class CalendarTests(PageTestBase):
    url = "/api/roster/calendar/"

    def setUp(self):
        super().setUp()
        self.login(self.manager)
        self.shift = self.make_shift(0, 9, 17)
        self.assign(self.shift, self.anita)
        self.scope = {"week": WEEK, "role": self.nurse.pk}

    def board(self):
        return self.client.get(self.url, self.scope).json()

    def edit(self, **changes):
        data = dict(self.scope, source=self.shift.pk, destination=self.shift.pk,
                    person=self.anita.pk, target=self.rahul.pk,
                    revision=self.board()["revision"])
        return self.client.post(self.url, data | changes, content_type="application/json",
                                HTTP_X_ORGANIZATION_ID="1")

    def test_move_and_conditional_refresh(self):
        data = self.board()
        self.assertEqual(self.client.get(self.url, {**self.scope, "revision": data["revision"]}).status_code, 204)
        result = self.edit()
        self.assertEqual(result.status_code, 200)
        self.assertNotEqual(result.json()["revision"], data["revision"])
        self.assertEqual(self.shift.assignments.get().employee, self.rahul)

    def test_release_and_fill_do_not_change_demand(self):
        self.assertEqual(self.edit(target=None).json()["filled"], 0)
        result = self.edit(person=None)
        self.assertEqual(result.json()["filled"], 1)
        self.assertEqual(result.json()["total"], 1)

    def test_full_slot_cannot_be_filled_again(self):
        self.assertEqual(self.edit(person=None).status_code, 400)
        self.assertEqual(self.shift.assignments.count(), 1)

    def test_duplicate_rejected_even_with_spare_capacity(self):
        self.shift.required_staff = 3
        self.shift.save()
        self.assign(self.shift, self.rahul)
        self.assertContains(self.edit(), "Already assigned", status_code=400)
        self.assertEqual(self.shift.assignments.count(), 2)

    def test_overlap_rejected(self):
        self.assign(self.make_shift(0, 16, 20), self.rahul)
        self.assertContains(self.edit(), "Overlaps", status_code=400)

    def test_previous_week_rest_and_exact_boundary(self):
        previous = self.make_shift(-1, 18, 23)
        self.assign(previous, self.rahul)
        self.assertContains(self.edit(), "11 hours", status_code=400)
        previous.end = previous.end.replace(hour=previous.end.hour-1)
        previous.save()
        self.assertEqual(self.edit().status_code, 200)

    def test_overnight_leave_blocks_a_move(self):
        night = self.make_shift(1, 23, 7)
        self.leave(self.rahul, 2, 2)
        self.assertContains(self.edit(source=night.pk, destination=night.pk, person=None),
                            "Approved leave", status_code=400)

    def test_week_cap_counts_later_assignments(self):
        self.rahul.max_hours_per_week = 12
        self.rahul.save()
        self.assign(self.make_shift(6, 8, 16), self.rahul)
        self.assertContains(self.edit(), "weekly limit", status_code=400)

    def test_cross_date_move_preserves_hours_for_same_person(self):
        self.anita.max_hours_per_week = 8
        self.anita.save()
        next_shift = self.make_shift(1, 9, 17)
        self.assertEqual(self.edit(destination=next_shift.pk, target=self.anita.pk).status_code, 200)
        self.assertFalse(self.shift.assignments.exists())
        self.assertEqual(next_shift.assignments.get().employee, self.anita)

    def test_cannot_transfer_to_unrelated_time(self):
        other = self.make_shift(1, 13, 19)
        self.assertEqual(self.edit(destination=other.pk).status_code, 400)

    def test_swap_commits_both_sides(self):
        other = self.make_shift(1, 8, 16)
        self.assign(other, self.rahul)
        self.assertEqual(self.edit(destination=other.pk, swap=True).status_code, 200)
        self.assertEqual(other.assignments.get().employee, self.anita)
        self.assertEqual(self.shift.assignments.get().employee, self.rahul)

    def test_invalid_swap_keeps_both_assignments(self):
        other = self.make_shift(1, 8, 16)
        self.assign(other, self.rahul)
        self.leave(self.rahul)
        self.assertEqual(self.edit(destination=other.pk, swap=True).status_code, 400)
        self.assertEqual(other.assignments.get().employee, self.rahul)
        self.assertEqual(self.shift.assignments.get().employee, self.anita)

    def test_stale_editor_receives_latest_board(self):
        old = self.board()["revision"]
        self.leave(self.rahul)
        res = self.edit(revision=old)
        self.assertEqual(res.status_code, 409)
        self.assertNotEqual(old, res.json()["board"]["revision"])
        self.assertEqual(self.shift.assignments.get().employee, self.anita)

    def test_scope_guards(self):
        other = Organization.objects.create(name="Other")
        role = Role.objects.create(organization=other, name="Nurse")
        person = self.make_employee("elsewhere", role=role)
        self.assertEqual(self.client.get(self.url, dict(self.scope, role=role.pk)).status_code, 404)
        self.assertEqual(self.edit(target=person.pk).status_code, 400)
        self.assertEqual(self.client.post(self.url, {}).status_code, 403)
        self.assertEqual(ShiftAssignment.objects.count(), 1)

    def test_inactive_or_wrong_role_rejected(self):
        wrong = self.make_employee("other", role=self.recep)
        self.assertEqual(self.edit(target=wrong.pk).status_code, 400)
        self.rahul.is_active = False
        self.rahul.save()
        self.assertEqual(self.edit().status_code, 400)

    def test_employee_cannot_read_or_write_board(self):
        self.login(self.anita.user)
        self.assertEqual(self.client.get(self.url, self.scope).status_code, 403)
        self.assertEqual(self.client.post(self.url, {}, HTTP_X_ORGANIZATION_ID="1").status_code, 403)
