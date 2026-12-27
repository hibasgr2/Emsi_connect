"""Accès Supabase avec le jeton de l'étudiant : la RLS s'applique (jamais service_role ici)."""
import os

from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
TABLE = "planning_sessions"


class PlanningStore:
    def __init__(self, token: str):
        self.client = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_ANON_KEY"])
        self.user_id = self.client.auth.get_user(token).user.id  # vérifie le jeton
        self.client.postgrest.auth(token)

    def list_sessions(self):
        return (self.client.table(TABLE).select("*").eq("user_id", self.user_id)
                .order("session_date").order("start_time").execute().data)

    def add_many(self, rows):
        # une seule requête : tout est enregistré, ou rien
        self.client.table(TABLE).insert([{**r, "user_id": self.user_id} for r in rows]).execute()

    def update(self, session_id, values):
        done = (self.client.table(TABLE).update(values).eq("id", session_id)
                .eq("user_id", self.user_id).execute())
        if not done.data:
            raise LookupError("Séance introuvable")

    def delete(self, session_id):
        done = (self.client.table(TABLE).delete().eq("id", session_id)
                .eq("user_id", self.user_id).execute())
        if not done.data:
            raise LookupError("Séance introuvable")
