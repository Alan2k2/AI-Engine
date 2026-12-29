<?php

namespace App\Http\Controllers;

use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Log;

/**
 * Return AI -> Laravel System Webhook Receiver Controller.
 *
 * Receives HMAC-SHA256 signed JSON payloads pushed back from the Python AI Engine:
 *   1. POST /api/webhooks/ai-report      (Daily/Weekly/Monthly/Yearly Employee & Team Reports)
 *   2. POST /api/webhooks/ai-automation  (Auto-Assign, Sprint Rebalance, Escalation Actions)
 *   3. POST /api/webhooks/ai-alert       (Burnout Risk, SLA Breach, Budget Overrun Alerts)
 */
class AIWebhookController extends Controller
{
    private function verifyHmacSignature(Request $request): bool
    {
        $secret = config('services.ai_engine.callback_secret', env('AI_ENGINE_CALLBACK_SECRET', ''));
        if (empty($secret)) {
            return false;
        }
        $expected = hash_hmac('sha256', $request->getContent(), $secret);
        $actual   = (string) $request->header('X-AI-Engine-Signature', '');

        return hash_equals($expected, $actual);
    }

    /**
     * Receives full Employee/Team AI Reports pushed back from Python AI Engine.
     */
    public function receiveReport(Request $request): JsonResponse
    {
        if (!$this->verifyHmacSignature($request)) {
            Log::warning('AI Webhook rejected: invalid HMAC signature.');
            return response()->json(['error' => 'Invalid X-AI-Engine-Signature'], 401);
        }

        $payload = $request->all();

        // Handle Admin UI connectivity test ping cleanly
        if (($payload['event'] ?? null) === 'ai_callback_test') {
            return response()->json([
                'received' => true,
                'verified_hmac' => true,
                'laravel_app' => config('app.name'),
                'timestamp' => now()->toIso8601String(),
            ]);
        }

        // Persist AI report into Laravel MySQL (example table: ai_reports)
        DB::table('ai_reports')->updateOrInsert(
            ['report_id' => $payload['report_id'] ?? uniqid('rep_')],
            [
                'employee_id'        => $payload['employee']['id'] ?? null,
                'productivity_score' => $payload['overall_productivity']['period_productivity_score'] ?? null,
                'burnout_risk_pct'   => $payload['ai_predictions']['burnout_risk_pct'] ?? null,
                'performance_segment'=> $payload['ai_predictions']['performance_segment'] ?? null,
                'report_json'        => json_encode($payload),
                'updated_at'         => now(),
                'created_at'         => now(),
            ]
        );

        return response()->json(['received' => true, 'report_id' => $payload['report_id'] ?? null]);
    }

    /**
     * Receives executable PMS Automation actions (task assignment, sprint moves, escalations).
     */
    public function receiveAutomationAction(Request $request): JsonResponse
    {
        if (!$this->verifyHmacSignature($request)) {
            return response()->json(['error' => 'Invalid X-AI-Engine-Signature'], 401);
        }

        $action = $request->input('action');
        if ($action === 'assign_task' && $request->filled('task_id') && $request->filled('assign_to_employee_id')) {
            DB::table('tasks')
                ->where('id', $request->input('task_id'))
                ->update(['employee_id' => $request->input('assign_to_employee_id'), 'updated_at' => now()]);
        }

        Log::info('AI Automation Action executed in Laravel', $request->all());
        return response()->json(['executed' => true, 'action' => $action]);
    }

    /**
     * Receives high-priority AI Alerts (Burnout Critical, SLA Breach, Budget Overrun).
     */
    public function receiveAlert(Request $request): JsonResponse
    {
        if (!$this->verifyHmacSignature($request)) {
            return response()->json(['error' => 'Invalid X-AI-Engine-Signature'], 401);
        }

        Log::warning('AI Engine Alert Received', $request->all());
        return response()->json(['acknowledged' => true]);
    }
}
