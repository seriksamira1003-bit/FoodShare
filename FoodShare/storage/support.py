"""Жергілікті қолдау өтініштері және әкімшімен хат алмасу."""
from .common import FoodShareError, now_iso


class SupportMixin:
    def _support_access(self, actor_id, ticket_id):
        actor = self._active_user(actor_id)
        row = self.connection.execute("SELECT * FROM support_tickets WHERE id=?", (ticket_id,)).fetchone()
        if not row or (row["user_id"] != actor_id and actor["role"] not in {"moderator", "superadmin"}):
            raise FoodShareError("Support ticket not found or permission denied.")
        return dict(row)

    @staticmethod
    def _support_body(body):
        body = str(body).strip()
        if not 2 <= len(body) <= 4000:
            raise FoodShareError("Support message must contain 2–4000 characters.")
        return body

    def create_ticket(self, actor_id, subject, body):
        subject = str(subject).strip()
        if not 3 <= len(subject) <= 120:
            raise FoodShareError("Support subject must contain 3–120 characters.")
        body = self._support_body(body)
        with self.transaction():
            self._active_user(actor_id)
            timestamp = now_iso()
            cursor = self.connection.execute(
                "INSERT INTO support_tickets(user_id,subject,created_at,updated_at) VALUES (?,?,?,?)",
                (actor_id, subject, timestamp, timestamp))
            ticket_id = cursor.lastrowid
            self.connection.execute("INSERT INTO support_messages(ticket_id,sender_id,body,created_at) VALUES (?,?,?,?)",
                                    (ticket_id, actor_id, body, timestamp))
        return ticket_id

    def tickets(self, actor_id):
        actor = self._active_user(actor_id)
        sql = """SELECT t.*,u.display_name FROM support_tickets t JOIN users u ON u.id=t.user_id"""
        params = ()
        if actor["role"] not in {"moderator", "superadmin"}:
            sql += " WHERE t.user_id=?"
            params = (actor_id,)
        sql += " ORDER BY t.updated_at DESC,t.id DESC"
        return [dict(row) for row in self.connection.execute(sql, params)]

    def ticket_messages(self, actor_id, ticket_id):
        self._support_access(actor_id, ticket_id)
        return [dict(row) for row in self.connection.execute("""SELECT m.*,u.display_name,
            COALESCE(s.staff_role,u.role) AS role FROM support_messages m
            JOIN users u ON u.id=m.sender_id LEFT JOIN staff_roles s ON s.user_id=u.id
            WHERE m.ticket_id=? ORDER BY m.id""", (ticket_id,))]

    def reply_ticket(self, actor_id, ticket_id, body):
        body = self._support_body(body)
        with self.transaction():
            ticket = self._support_access(actor_id, ticket_id)
            if ticket["status"] != "open":
                raise FoodShareError("Reopen this support ticket before replying.")
            timestamp = now_iso()
            self.connection.execute("INSERT INTO support_messages(ticket_id,sender_id,body,created_at) VALUES (?,?,?,?)",
                                    (ticket_id, actor_id, body, timestamp))
            self.connection.execute("UPDATE support_tickets SET updated_at=? WHERE id=?", (timestamp, ticket_id))

    def set_ticket_status(self, actor_id, ticket_id, status):
        if status not in {"open", "closed"}:
            raise FoodShareError("Invalid support ticket status.")
        with self.transaction():
            self._support_access(actor_id, ticket_id)
            self.connection.execute("UPDATE support_tickets SET status=?,updated_at=? WHERE id=?",
                                    (status, now_iso(), ticket_id))
