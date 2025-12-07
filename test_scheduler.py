"""
Test AI Scheduler

Quick test to verify scheduler initialization and job scheduling.
Does NOT actually run the AI tiers (would require API keys).
"""

import asyncio
from src.execution.scheduler import AIScheduler
from datetime import datetime


async def test_scheduler_initialization():
    """Test scheduler can be initialized"""
    print("\n=== Testing Scheduler Initialization ===")

    scheduler = AIScheduler()

    assert scheduler.haiku is not None, "Haiku Scout should be initialized"
    assert scheduler.sonnet is not None, "Sonnet Tactician should be initialized"
    assert scheduler.opus is not None, "Opus Strategist should be initialized"
    assert scheduler.risk_manager is not None, "Risk Manager should be initialized"
    assert scheduler.bridge is not None, "Context Bridge should be initialized"
    assert scheduler.storage is not None, "Market Storage should be initialized"

    print("[PASS] Scheduler initialized with all components")


async def test_scheduler_jobs():
    """Test scheduler job configuration"""
    print("\n=== Testing Scheduler Jobs ===")

    scheduler = AIScheduler()
    scheduler.start()

    try:
        # Check jobs are scheduled
        jobs = scheduler.scheduler.get_jobs()
        assert len(jobs) == 3, f"Should have 3 jobs, got {len(jobs)}"

        job_ids = [job.id for job in jobs]
        assert 'haiku_scout' in job_ids, "Haiku Scout job missing"
        assert 'sonnet_tactician' in job_ids, "Sonnet Tactician job missing"
        assert 'opus_strategist' in job_ids, "Opus Strategist job missing"

        print(f"[PASS] All 3 jobs scheduled correctly")

        # Print job details
        for job in jobs:
            print(f"  - {job.name}")
            print(f"    ID: {job.id}")
            print(f"    Trigger: {job.trigger}")
            print(f"    Next run: {job.next_run_time}")

    finally:
        scheduler.stop()


async def test_scheduler_status():
    """Test scheduler status reporting"""
    print("\n=== Testing Scheduler Status ===")

    scheduler = AIScheduler()
    scheduler.start()

    try:
        status = scheduler.get_status()

        assert status['running'] is True, "Scheduler should be running"
        assert len(status['jobs']) == 3, "Should report 3 jobs"
        assert 'escalation_stats' in status, "Should include escalation stats"
        assert 'last_runs' in status, "Should include last run times"

        print("[PASS] Status reporting works correctly")
        print(f"Status: {status}")

    finally:
        scheduler.stop()


async def test_scheduler_lifecycle():
    """Test scheduler start/stop"""
    print("\n=== Testing Scheduler Lifecycle ===")

    scheduler = AIScheduler()

    # Initially not running
    assert not scheduler.is_running, "Scheduler should not be running initially"

    # Start
    scheduler.start()
    assert scheduler.is_running, "Scheduler should be running after start()"

    # Stop
    scheduler.stop()
    assert not scheduler.is_running, "Scheduler should not be running after stop()"

    print("[PASS] Scheduler lifecycle works correctly")


async def test_escalation_tracking():
    """Test escalation statistics tracking"""
    print("\n=== Testing Escalation Tracking ===")

    scheduler = AIScheduler()

    # Check initial stats
    stats = scheduler.escalation_stats
    assert stats['haiku_to_sonnet'] == 0, "Initial haiku->sonnet count should be 0"
    assert stats['sonnet_to_opus'] == 0, "Initial sonnet->opus count should be 0"
    assert stats['total_runs']['haiku'] == 0, "Initial haiku runs should be 0"

    print("[PASS] Escalation tracking initialized correctly")
    print(f"Initial stats: {stats}")


async def main():
    """Run all scheduler tests"""
    print("=" * 60)
    print("AI SCHEDULER TEST SUITE")
    print("=" * 60)

    try:
        await test_scheduler_initialization()
        await test_scheduler_jobs()
        await test_scheduler_status()
        await test_scheduler_lifecycle()
        await test_escalation_tracking()

        print("\n" + "=" * 60)
        print("[PASS] ALL SCHEDULER TESTS PASSED")
        print("=" * 60)

        print("\nNOTE: This only tests scheduler infrastructure.")
        print("Actual AI tier execution requires API keys and will be tested separately.")

    except AssertionError as e:
        print(f"\n[FAIL] TEST FAILED: {e}")
        raise
    except Exception as e:
        print(f"\n[FAIL] UNEXPECTED ERROR: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())
