import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import auth, billing, db, projects


class AppTest(unittest.TestCase):
    def setUp(self):
        self.conn = db.connect()
        self.user = auth.create_user(self.conn, "ada@example.com")
        self.other = auth.create_user(self.conn, "bob@example.com")

    def test_schema_version(self):
        self.assertEqual(self.conn.execute("PRAGMA user_version").fetchone()[0], 3)

    def test_projects_are_private_to_their_owner(self):
        pid = projects.create_project(self.conn, self.user, "roadmap")
        self.assertEqual(projects.list_projects(self.conn, self.other), [])
        with self.assertRaises(PermissionError):
            projects.rename_project(self.conn, self.other, pid, "mine now")

    def test_free_plan_project_limit(self):
        for name in ("a", "b", "c"):
            projects.create_project(self.conn, self.user, name)
        with self.assertRaises(PermissionError):
            projects.create_project(self.conn, self.user, "d")

    def test_downgrade_keeps_extra_projects_read_only(self):
        billing.change_plan(self.conn, self.user, "pro")
        for name in ("a", "b", "c", "d", "e"):
            projects.create_project(self.conn, self.user, name)
        billing.change_plan(self.conn, self.user, "free")
        rows = projects.list_projects(self.conn, self.user)
        self.assertEqual([row["read_only"] for row in rows], [0, 0, 0, 1, 1])

    def test_deleted_projects_are_hidden_not_removed(self):
        pid = projects.create_project(self.conn, self.user, "tmp")
        projects.delete_project(self.conn, self.user, pid)
        self.assertEqual(projects.list_projects(self.conn, self.user), [])
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
