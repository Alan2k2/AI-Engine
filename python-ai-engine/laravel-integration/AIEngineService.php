<?php

namespace App\Services;

use Illuminate\Support\Facades\Http;
use Illuminate\Http\Client\Response;

/**
 * Drop-in Laravel Service to send MySQL attendance & task data to the Python AI Engine
 * and receive Daily, Weekly, Monthly, and Yearly AI Reports.
 *
 * Add to Laravel .env:
 *   AI_ENGINE_URL=http://127.0.0.1:8000
 *   AI_ENGINE_API_KEY=laravel_ai_secret_key_change_me
 */
class AIEngineService
{
    private string $baseUrl;
    private string $apiKey;

    public function __construct()
    {
        $this->baseUrl = rtrim(config('services.ai_engine.url', env('AI_ENGINE_URL', 'http://127.0.0.1:8000')), '/');
        $this->apiKey  = config('services.ai_engine.api_key', env('AI_ENGINE_API_KEY', 'laravel_ai_secret_key_change_me'));
    }

    /**
     * Send an employee's attendance logs + tasks from Laravel MySQL to the AI Engine
     * and receive Daily, Weekly, Monthly, Yearly + TensorFlow neural analysis.
     */
    public function analyzeEmployee(
        array $employee,
        array $attendanceLogs,
        array $tasks,
        array $periods = ['daily', 'weekly', 'monthly', 'yearly'],
        ?string $callbackUrl = null
    ): array {
        $payload = [
            'employee'        => $employee,
            'attendance_logs' => $attendanceLogs,
            'tasks'           => $tasks,
            'periods'         => $periods,
            'callback_url'    => $callbackUrl,
        ];

        /** @var Response $response */
        $response = Http::timeout(30)
            ->withHeaders(['X-API-Key' => $this->apiKey])
            ->post("{$this->baseUrl}/api/v1/analyze", $payload);

        $response->throw();
        return $response->json();
    }

    /**
     * Verify an employee's check-in photo using OpenCV face + quality detection.
     */
    public function verifyCheckInPhoto(string $absoluteImagePath): array
    {
        $response = Http::timeout(20)
            ->withHeaders(['X-API-Key' => $this->apiKey])
            ->attach('photo', file_get_contents($absoluteImagePath), basename($absoluteImagePath))
            ->post("{$this->baseUrl}/api/v1/vision/verify-checkin");

        $response->throw();
        return $response->json();
    }

    /**
     * Ask the AI Chat Assistant about the employee's latest analyzed report.
     */
    public function chat(string $employeeId, string $message, ?string $reportId = null): array
    {
        $response = Http::timeout(15)
            ->withHeaders(['X-API-Key' => $this->apiKey])
            ->post("{$this->baseUrl}/api/v1/chat", [
                'employee_id' => $employeeId,
                'report_id'   => $reportId,
                'message'     => $message,
            ]);

        $response->throw();
        return $response->json();
    }

    /** Smart Auto-Task Assignment: returns best employee + predicted hours + on-time prob. */
    public function autoAssignTask(array $task, array $candidates): array
    {
        return Http::timeout(15)
            ->withHeaders(['X-API-Key' => $this->apiKey])
            ->post("{$this->baseUrl}/api/v1/automation/assign-task", [
                'task' => $task,
                'candidates' => $candidates,
            ])->throw()->json();
    }

    /** Sprint Auto-Rebalancer: moves tasks off overloaded/high-burnout employees. */
    public function rebalanceSprint(string $sprintName, array $team, array $tasks): array
    {
        return Http::timeout(15)
            ->withHeaders(['X-API-Key' => $this->apiKey])
            ->post("{$this->baseUrl}/api/v1/automation/rebalance-sprint", [
                'sprint_name' => $sprintName,
                'team' => $team,
                'tasks' => $tasks,
            ])->throw()->json();
    }

    /** AI Effort & Deadline Estimator before creating a task in Laravel. */
    public function estimateTask(array $payload): array
    {
        return Http::timeout(15)
            ->withHeaders(['X-API-Key' => $this->apiKey])
            ->post("{$this->baseUrl}/api/v1/automation/estimate-task", $payload)
            ->throw()->json();
    }

    /** Project Health Score & Predicted Slip Days. */
    public function evaluateProjectHealth(array $projectMetrics): array
    {
        return Http::timeout(15)
            ->withHeaders(['X-API-Key' => $this->apiKey])
            ->post("{$this->baseUrl}/api/v1/automation/project-health", $projectMetrics)
            ->throw()->json();
    }

    /** Automated Daily Standup & Executive Digest Generator. */
    public function generateStandupDigest(array $payload): array
    {
        return Http::timeout(15)
            ->withHeaders(['X-API-Key' => $this->apiKey])
            ->post("{$this->baseUrl}/api/v1/automation/standup-digest", $payload)
            ->throw()->json();
    }

    /** Autonomous Escalation & Policy Action Evaluator. */
    public function evaluateAutomationRules(array $employees): array
    {
        return Http::timeout(15)
            ->withHeaders(['X-API-Key' => $this->apiKey])
            ->post("{$this->baseUrl}/api/v1/automation/evaluate-rules", [
                'employees' => $employees,
            ])->throw()->json();
    }

    /** AI Email Auto-Reply (classifies intent, drafts reply, optionally sends via SMTP). */
    public function autoReplyEmail(array $emailPayload): array
    {
        return Http::timeout(20)
            ->withHeaders(['X-API-Key' => $this->apiKey])
            ->post("{$this->baseUrl}/api/v1/mail/auto-reply", $emailPayload)
            ->throw()->json();
    }

    /** AI Smart Auto-Send Mailer (burnout alerts, overdue reminders, reports, digests). */
    public function sendSmartEmail(array $payload): array
    {
        return Http::timeout(20)
            ->withHeaders(['X-API-Key' => $this->apiKey])
            ->post("{$this->baseUrl}/api/v1/mail/send-smart", $payload)
            ->throw()->json();
    }

    /** Multi-step Autonomous Agent Workflow (rules + sprint rebalance + auto-emails). */
    public function runAutonomousWorkflow(array $payload): array
    {
        return Http::timeout(30)
            ->withHeaders(['X-API-Key' => $this->apiKey])
            ->post("{$this->baseUrl}/api/v1/agent/run-workflow", $payload)
            ->throw()->json();
    }

    /** Extract tasks, decisions, and blockers from meeting notes/transcripts. */
    public function extractMeetingActions(string $title, string $transcript, string $defaultAssignee = 'Unassigned'): array
    {
        return Http::timeout(15)
            ->withHeaders(['X-API-Key' => $this->apiKey])
            ->post("{$this->baseUrl}/api/v1/agent/extract-meeting-actions", [
                'meeting_title' => $title,
                'transcript' => $transcript,
                'default_assignee' => $defaultAssignee,
            ])->throw()->json();
    }

    /** AI Leave Approval Advisor with automatic handover/burnout check & reply email. */
    public function evaluateLeaveRequest(array $payload): array
    {
        return Http::timeout(15)
            ->withHeaders(['X-API-Key' => $this->apiKey])
            ->post("{$this->baseUrl}/api/v1/agent/evaluate-leave", $payload)
            ->throw()->json();
    }

    /** Enterprise: AI Performance Appraisal & Increment Band Advisor. */
    public function generateAppraisal(array $payload): array
    {
        return Http::timeout(15)
            ->withHeaders(['X-API-Key' => $this->apiKey])
            ->post("{$this->baseUrl}/api/v1/enterprise/appraisal", $payload)
            ->throw()->json();
    }

    /** Enterprise: AI Attrition & Retention Intervention Plan. */
    public function evaluateRetentionRisk(array $payload): array
    {
        return Http::timeout(15)
            ->withHeaders(['X-API-Key' => $this->apiKey])
            ->post("{$this->baseUrl}/api/v1/enterprise/retention-plan", $payload)
            ->throw()->json();
    }

    /** Enterprise: Client SLA Breach & Penalty Exposure Guard. */
    public function evaluateSlaGuard(array $payload): array
    {
        return Http::timeout(15)
            ->withHeaders(['X-API-Key' => $this->apiKey])
            ->post("{$this->baseUrl}/api/v1/enterprise/sla-guard", $payload)
            ->throw()->json();
    }

    /** Enterprise: Project Budget, CPI & Burn-Rate Forecaster. */
    public function forecastProjectBudget(array $payload): array
    {
        return Http::timeout(15)
            ->withHeaders(['X-API-Key' => $this->apiKey])
            ->post("{$this->baseUrl}/api/v1/enterprise/budget-forecast", $payload)
            ->throw()->json();
    }

    /** Enterprise: Team Skill-Gap & Bus-Factor Analyzer. */
    public function analyzeSkillGaps(array $payload): array
    {
        return Http::timeout(15)
            ->withHeaders(['X-API-Key' => $this->apiKey])
            ->post("{$this->baseUrl}/api/v1/enterprise/skill-gap", $payload)
            ->throw()->json();
    }
}
