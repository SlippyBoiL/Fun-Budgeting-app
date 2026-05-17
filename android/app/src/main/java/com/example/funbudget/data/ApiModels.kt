package com.example.funbudget.data

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
data class DashboardDto(
    val accounts: List<AccountDto>,
    val transactions: List<TransactionDto>,
    val budgets: List<BudgetDto>,
    val bosses: List<BossStatusDto>,
    val player: PlayerProfileDto,
)

@Serializable
data class AccountDto(
    val id: String,
    val name: String,
    val mask: String? = null,
    val type: String,
    val subtype: String? = null,
    @SerialName("current_balance") val currentBalance: Double,
)

@Serializable
data class TransactionDto(
    val id: String,
    @SerialName("account_id") val accountId: String,
    val date: String,
    @SerialName("merchant_name") val merchantName: String,
    val amount: Double,
    val direction: String,
    val category: String? = null,
    val pending: Boolean = false,
)

@Serializable
data class BudgetDto(
    val category: String,
    @SerialName("monthly_limit") val monthlyLimit: Double,
)

@Serializable
data class BossStatusDto(
    val category: String,
    @SerialName("monthly_limit") val monthlyLimit: Double,
    val spent: Double,
    @SerialName("health_percent") val healthPercent: Int,
    val defeated: Boolean,
)

@Serializable
data class PlayerProfileDto(
    val xp: Int,
    val level: Int,
    @SerialName("streak_days") val streakDays: Int,
    @SerialName("unlocked_achievements") val unlockedAchievements: List<AchievementDto>,
)

@Serializable
data class AchievementDto(
    val code: String,
    val title: String,
    val description: String,
    @SerialName("unlocked_at") val unlockedAt: String? = null,
)

@Serializable
data class SyncSummaryDto(
    @SerialName("imported_transactions") val importedTransactions: Int,
    @SerialName("total_transactions") val totalTransactions: Int,
    @SerialName("xp_awarded") val xpAwarded: Int,
)
