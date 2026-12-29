<?php

/**
 * Add these routes to your Laravel `routes/api.php`
 *
 * Direction 1 (Laravel -> AI Engine): triggered by your Laravel PMS UI / Scheduler
 * Direction 2 (AI Engine -> Laravel): HMAC-SHA256 verified return webhooks
 */

use App\Http\Controllers\AIWebhookController;
use App\Services\AIEngineService;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Route;

// --- Return AI -> Laravel System Webhook APIs ---
Route::prefix('webhooks')->group(function () {
    Route::post('/ai-report',     [AIWebhookController::class, 'receiveReport']);
    Route::post('/ai-automation', [AIWebhookController::class, 'receiveAutomationAction']);
    Route::post('/ai-alert',      [AIWebhookController::class, 'receiveAlert']);
});

// --- Example Laravel -> AI Engine Trigger Endpoints ---
Route::middleware('auth:sanctum')->prefix('ai')->group(function () {
    Route::post('/employee/{id}/analyze', function (Request $request, string $id, AIEngineService $ai) {
        return $ai->analyzeEmployee(
            employee: $request->input('employee'),
            attendanceLogs: $request->input('attendance_logs', []),
            tasks: $request->input('tasks', []),
            periods: ['daily', 'weekly', 'monthly', 'yearly'],
            callbackUrl: url('/api/webhooks/ai-report')
        );
    });

    Route::post('/chat', fn (Request $r, AIEngineService $ai) =>
        $ai->chat($r->input('employee_id'), $r->input('message'), $r->input('report_id'))
    );
});
