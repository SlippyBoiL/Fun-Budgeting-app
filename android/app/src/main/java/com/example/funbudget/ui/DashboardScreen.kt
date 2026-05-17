package com.example.funbudget.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.example.funbudget.data.BossStatusDto
import com.example.funbudget.data.BudgetRepository
import com.example.funbudget.data.DashboardDto
import com.example.funbudget.data.TransactionDto
import java.text.NumberFormat
import kotlinx.coroutines.launch

@Composable
fun DashboardRoute(
    repository: BudgetRepository,
    modifier: Modifier = Modifier,
) {
    val scope = rememberCoroutineScope()
    var dashboard by remember { mutableStateOf<DashboardDto?>(null) }
    var isLoading by remember { mutableStateOf(true) }
    var error by remember { mutableStateOf<String?>(null) }

    fun refresh(syncFirst: Boolean) {
        scope.launch {
            isLoading = true
            error = null
            runCatching {
                if (syncFirst) repository.sync()
                repository.dashboard()
            }.onSuccess {
                dashboard = it
            }.onFailure {
                error = it.message ?: "Unable to load budget data"
            }
            isLoading = false
        }
    }

    LaunchedEffect(Unit) {
        refresh(syncFirst = true)
    }

    Surface(modifier = modifier.fillMaxSize()) {
        when {
            isLoading && dashboard == null -> LoadingState()
            error != null && dashboard == null -> ErrorState(error.orEmpty()) { refresh(syncFirst = false) }
            dashboard != null -> DashboardContent(
                dashboard = dashboard!!,
                isLoading = isLoading,
                error = error,
                onSync = { refresh(syncFirst = true) },
            )
        }
    }
}

@Composable
private fun LoadingState() {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(24.dp),
        verticalArrangement = Arrangement.Center,
    ) {
        Text("Summoning your budget quest...", style = MaterialTheme.typography.headlineSmall)
        Spacer(Modifier.height(16.dp))
        LinearProgressIndicator(modifier = Modifier.fillMaxWidth())
    }
}

@Composable
private fun ErrorState(message: String, onRetry: () -> Unit) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(24.dp),
        verticalArrangement = Arrangement.Center,
    ) {
        Text("The treasury gate is closed", style = MaterialTheme.typography.headlineSmall)
        Text(message, modifier = Modifier.padding(top = 8.dp))
        Button(onClick = onRetry, modifier = Modifier.padding(top = 16.dp)) {
            Text("Try again")
        }
    }
}

@Composable
private fun DashboardContent(
    dashboard: DashboardDto,
    isLoading: Boolean,
    error: String?,
    onSync: () -> Unit,
) {
    LazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        item {
            HeroCard(dashboard = dashboard, isLoading = isLoading, error = error, onSync = onSync)
        }
        items(dashboard.bosses) { boss ->
            BossCard(boss)
        }
        item {
            Text(
                "Recent quests",
                style = MaterialTheme.typography.titleLarge,
                fontWeight = FontWeight.Bold,
                modifier = Modifier.padding(top = 8.dp),
            )
        }
        items(dashboard.transactions) { transaction ->
            TransactionRow(transaction)
        }
    }
}

@Composable
private fun HeroCard(
    dashboard: DashboardDto,
    isLoading: Boolean,
    error: String?,
    onSync: () -> Unit,
) {
    Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF2E1065))) {
        Column(Modifier.padding(20.dp)) {
            Text(
                "Level ${dashboard.player.level} Budget Adventurer",
                color = Color.White,
                style = MaterialTheme.typography.headlineSmall,
                fontWeight = FontWeight.Bold,
            )
            Text(
                "${dashboard.player.xp} XP • ${dashboard.player.streakDays}-day streak",
                color = Color(0xFFE9D5FF),
                modifier = Modifier.padding(top = 6.dp),
            )
            if (error != null) {
                Text(error, color = Color(0xFFFCA5A5), modifier = Modifier.padding(top = 8.dp))
            }
            Button(
                onClick = onSync,
                enabled = !isLoading,
                modifier = Modifier.padding(top = 16.dp),
            ) {
                Text(if (isLoading) "Syncing..." else "Sync bank quests")
            }
        }
    }
}

@Composable
private fun BossCard(boss: BossStatusDto) {
    Card {
        Column(Modifier.padding(16.dp)) {
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                Text("${boss.category} Boss", fontWeight = FontWeight.Bold)
                Text("${boss.healthPercent}% HP")
            }
            LinearProgressIndicator(
                progress = { boss.healthPercent / 100f },
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(top = 10.dp),
                color = if (boss.healthPercent > 25) Color(0xFF22C55E) else Color(0xFFEF4444),
            )
            Text(
                "${currency(boss.spent)} spent of ${currency(boss.monthlyLimit)}",
                style = MaterialTheme.typography.bodyMedium,
                modifier = Modifier.padding(top = 8.dp),
            )
        }
    }
}

@Composable
private fun TransactionRow(transaction: TransactionDto) {
    Card {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp),
            horizontalArrangement = Arrangement.SpaceBetween,
        ) {
            Column(Modifier.weight(1f)) {
                Text(transaction.merchantName, fontWeight = FontWeight.SemiBold)
                Text(transaction.category ?: "Uncategorized", style = MaterialTheme.typography.bodySmall)
            }
            Text(
                text = currency(transaction.amount),
                color = if (transaction.direction == "incoming") Color(0xFF15803D) else Color.Unspecified,
            )
        }
    }
}

private fun currency(amount: Double): String =
    NumberFormat.getCurrencyInstance().format(amount)
