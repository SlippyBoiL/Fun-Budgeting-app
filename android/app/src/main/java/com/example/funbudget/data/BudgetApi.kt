package com.example.funbudget.data

import retrofit2.http.GET
import retrofit2.http.POST

interface BudgetApi {
    @GET("api/dashboard")
    suspend fun dashboard(): DashboardDto

    @POST("api/sync")
    suspend fun sync(): SyncSummaryDto
}
