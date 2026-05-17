package com.example.funbudget.data

import com.example.funbudget.BuildConfig
import com.jakewharton.retrofit2.converter.kotlinx.serialization.asConverterFactory
import kotlinx.serialization.json.Json
import okhttp3.MediaType.Companion.toMediaType
import retrofit2.Retrofit

class BudgetRepository(
    private val api: BudgetApi = createApi(),
) {
    suspend fun dashboard(): DashboardDto = api.dashboard()

    suspend fun sync(): SyncSummaryDto = api.sync()
}

private fun createApi(): BudgetApi {
    val json = Json {
        ignoreUnknownKeys = true
    }
    val retrofit = Retrofit.Builder()
        .baseUrl(BuildConfig.BACKEND_BASE_URL)
        .addConverterFactory(json.asConverterFactory("application/json".toMediaType()))
        .build()

    return retrofit.create(BudgetApi::class.java)
}
