"""
Masterchef Gica V6.4
Autonomous Agent
"""

import argparse
import sys
import time

from push_sender import (
    SafeSession,
    load_config,
    prepare_vapid,
    authenticate_bot,
    validate_device,
    send_notification,
)


MAX_JOBS = 12
MAX_PUSH = 20
MAX_RUNTIME = 420


class AgentError(RuntimeError):
    pass


class AutonomousAgent:

    def __init__(self):

        self.config = load_config()

        self.session = SafeSession()

        self.token = authenticate_bot(
            self.config,
            self.session,
        )

        self.vapid_private = prepare_vapid(
            self.config
        )

        self.started_at = time.monotonic()

        self.stats = {
            "scheduled": 0,
            "completed": 0,
            "failed": 0,
            "sent": 0,
            "push_failed": 0,
            "expired": 0,
            "invalid": 0,
        }

    def rpc(self, function, payload=None):

        response = self.session.post(

            self.config["supabase_url"]
            + "/rest/v1/rpc/"
            + function,

            headers={
                "apikey": self.config["supabase_key"],
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
            },

            json=payload or {},

        )

        if response.status_code != 200:

            raise AgentError(
                f"RPC {function}: HTTP "
                f"{response.status_code}"
            )

        try:

            return response.json()

        except ValueError:

            raise AgentError(
                f"Invalid response: {function}"
            )

    def time_available(self):

        return (
            time.monotonic() - self.started_at
            < MAX_RUNTIME
        )

    def schedule(self):

        result = self.rpc(
            "agent_schedule_jobs"
        )

        if type(result) is not int or result < 0:

            raise AgentError(
                "Invalid scheduler response"
            )

        self.stats["scheduled"] = result

        print(
            f"[OK] New jobs scheduled: {result}"
        )

    def complete_job(self, job, result):

        completed = self.rpc(

            "agent_complete_job",

            {
                "p_job_id": job["id"],
                "p_lock_token": job["lock_token"],
                "p_result": result,
            },

        )

        if completed is not True:

            raise AgentError(
                "Job completion rejected"
            )

        self.stats["completed"] += 1

    def fail_job(self, job, error):

        failed = self.rpc(

            "agent_fail_job",

            {
                "p_job_id": job["id"],
                "p_lock_token": job["lock_token"],
                "p_error": error[:500],
            },

        )

        if failed is not True:

            raise AgentError(
                "Job failure registration rejected"
            )

        self.stats["failed"] += 1

    def execute_job(self, job):

        job_type = job["job_type"]

        params = {
            "p_job_id": job["id"],
            "p_lock_token": job["lock_token"],
        }

        if job_type == "weekly_menu":

            result = self.rpc(
                "agent_generate_menu",
                params,
            )

        elif job_type == "shopping_list":

            shopping = self.rpc(
                "agent_generate_shopping",
                params,
            )

            if not isinstance(shopping, dict):

                raise AgentError(
                    "Invalid shopping result"
                )

            notifications = self.rpc(
                "agent_generate_notifications",
                params,
            )

            if not isinstance(notifications, dict):

                raise AgentError(
                    "Invalid notification result"
                )

            result = {
                "shopping": shopping,
                "notifications": notifications,
            }

        elif job_type == "daily_dinner":

            result = self.rpc(
                "agent_generate_notifications",
                params,
            )

        else:

            raise AgentError(
                "Unsupported job type"
            )

        if not isinstance(result, dict):

            raise AgentError(
                "Invalid job result"
            )

        return result

    def process_jobs(self):

        for _ in range(MAX_JOBS):

            if not self.time_available():

                break

            job = self.rpc(
                "agent_claim_job"
            )

            if job is None:

                print("[OK] No pending jobs")

                break

            if not isinstance(job, dict):

                raise AgentError(
                    "Invalid claimed job"
                )

            print(
                "[JOB]",
                job["job_key"],
                "attempt",
                job["attempts"],
            )

            try:

                result = self.execute_job(job)

                self.complete_job(
                    job,
                    result,
                )

                print(
                    "[OK] Job completed:",
                    job["job_key"],
                )

            except Exception as exc:

                error = (

                    str(exc)

                    if isinstance(exc, AgentError)

                    else type(exc).__name__

                )

                print(
                    "[ERROR] Job failed:",
                    job["job_key"],
                    error,
                )

                self.fail_job(
                    job,
                    error,
                )

    def finish_push(self, delivery, result):

        completed = self.rpc(

            "agent_finish_push",

            {
                "p_outbox_id": delivery["outbox_id"],
                "p_lock_token": delivery["lock_token"],
                "p_result": result,
            },

        )

        if completed is not True:

            raise AgentError(
                "Push result registration rejected"
            )

    def process_push(self):

        for _ in range(MAX_PUSH):

            if not self.time_available():

                break

            delivery = self.rpc(
                "agent_claim_push"
            )

            if delivery is None:

                print("[OK] No pending push deliveries")

                break

            if not isinstance(delivery, dict):

                raise AgentError(
                    "Invalid push delivery"
                )

            try:

                valid = validate_device(delivery)

                if not valid:

                    result = "invalid"

                else:

                    result = send_notification(

                        delivery,

                        self.config,

                        self.vapid_private,

                        self.session,

                    )

                    if result == "success":

                        result = "sent"

                    elif result not in (
                        "sent",
                        "failed",
                        "expired",
                    ):

                        result = "failed"

            except Exception:

                result = "failed"

            self.finish_push(
                delivery,
                result,
            )

            if result == "sent":

                self.stats["sent"] += 1

            elif result == "expired":

                self.stats["expired"] += 1

            elif result == "invalid":

                self.stats["invalid"] += 1

            else:

                self.stats["push_failed"] += 1

            print(
                "[PUSH]",
                delivery.get("platform", "unknown"),
                result,
            )

    def summary(self):

        print()
        print("=" * 50)
        print("MASTERCHEF GICA V6.4 - SUMMARY")
        print("=" * 50)

        for key, value in self.stats.items():

            print(f"{key}: {value}")

        print("=" * 50)

    def run(self, live=False):

        if not live:

            print(
                "[OK] Dry run: authentication "
                "and VAPID configuration verified"
            )

            print(
                "[OK] No jobs created, "
                "no notifications sent"
            )

            return 0

        self.schedule()

        self.process_jobs()

        self.process_push()

        self.summary()

        if (

            self.stats["failed"] > 0

            or self.stats["push_failed"] > 0

            or self.stats["invalid"] > 0

            or self.stats["expired"] > 0

        ):

            return 1

        return 0


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--live",
        action="store_true",
        help="Execute real autonomous jobs",
    )

    args = parser.parse_args()

    print(
        "Masterchef Gica V6.4 - Autonomous Agent"
    )

    print(
        "Mode:",
        "LIVE" if args.live else "DRY RUN",
    )

    agent = None

    try:

        agent = AutonomousAgent()

        return agent.run(
            live=args.live
        )

    except AgentError as exc:

        print(
            "[ERROR]",
            str(exc),
        )

        return 1

    except Exception as exc:

        print(
            "[ERROR]",
            type(exc).__name__,
        )

        return 1

    finally:

        if agent is not None:

            agent.session.close()


if __name__ == "__main__":

    sys.exit(main())
