package com.freelanceai

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.unit.dp
import androidx.lifecycle.viewmodel.compose.viewModel
import org.json.*

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            MaterialTheme(colorScheme = darkColorScheme(
                primary = Color(0xFF22D3EE), secondary = Color(0xFF3B82F6),
                background = Color(0xFF050B18), surface = Color(0xFF0C1830), surfaceVariant = Color(0xFF12233F))) { App() }
        }
    }
}

fun JSONArray.objects() = (0 until length()).map { getJSONObject(it) }
fun body(vararg p: Pair<String, Any>) = JSONObject(mapOf(*p))

@Composable
fun Field(label: String, value: String, secret: Boolean = false, change: (String) -> Unit) =
    OutlinedTextField(value, change, Modifier.fillMaxWidth(), label = { Text(label) },
        visualTransformation = if (secret) PasswordVisualTransformation() else VisualTransformation.None)

@Composable
fun Item(title: String, text: String = "", actions: @Composable RowScope.() -> Unit = {}) =
    Card(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(14.dp)) {
            Text(title, style = MaterialTheme.typography.titleMedium)
            if (text.isNotBlank()) Text(text)
            Row(content = actions)
        }
    }

@Composable
fun App(vm: Vm = viewModel()) {
    val tabs = listOf("Home", "CEO", "Plugins", "Business", "Setup")
    var tab by rememberSaveable { mutableIntStateOf(0) }
    var a by rememberSaveable { mutableStateOf("") }
    var b by rememberSaveable { mutableStateOf("") }
    Scaffold(bottomBar = {
        NavigationBar {
            tabs.forEachIndexed { i, name ->
                NavigationBarItem(tab == i, { tab = i; a = ""; b = "" }, icon = {}, label = { Text(name) })
            }
        }
    }) { pad ->
        LazyColumn(Modifier.fillMaxSize().padding(pad).padding(horizontal = 16.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp)) {
            item {
                Text("FREELANCE_AI", style = MaterialTheme.typography.headlineMedium, color = MaterialTheme.colorScheme.primary)
                Text(if (vm.online) "Backend connected" else "Backend offline")
                if (vm.message.isNotBlank()) TextButton({ vm.message = "" }) { Text(vm.message.take(300) + "  (hide)") }
            }
            when (tab) {
                0 -> item {
                    val d = vm.dash
                    if (vm.online) {
                        Item("Profit ₹${d.optDouble("profit")}", "Income ₹${d.optDouble("income")}, expense ₹${d.optDouble("expense")}")
                        Item("${d.optInt("active_tasks")} active tasks", "${d.optInt("pending_approvals")} approvals pending")
                        Item("${d.optInt("projects")} projects", "${d.optInt("clients")} clients")
                        Item("AI providers", d.optJSONArray("providers")?.join(", ") ?: "")
                    }
                    val stopped = d.optBoolean("stopped")
                    Button({ vm.act(if (stopped) "system/resume" else "system/emergency-stop") },
                        Modifier.fillMaxWidth(), colors = ButtonDefaults.buttonColors(
                            containerColor = if (stopped) Color(0xFF16A34A) else Color(0xFFDC2626), contentColor = Color.White)
                    ) { Text(if (stopped) "Resume work" else "Emergency Stop") }
                }
                1 -> {
                    item {
                        Field("CEO ko command dein", a) { a = it }
                        Button({ vm.act("ceo/execute", body("text" to a)); a = "" }, enabled = a.length >= 3) { Text("Run command") }
                    }
                    items(vm.tasks.objects()) { t ->
                        Item("${t.getString("agent")}: ${t.getString("status")}",
                            listOf(t.getString("input"), t.optString("output"), t.optString("error")).filter { it.isNotBlank() }.joinToString("\n\n")) {
                            if (t.getString("status") == "queued") TextButton({ vm.act("tasks/${t.getInt("id")}/cancel") }) { Text("Cancel") }
                        }
                    }
                }
                2 -> {
                    items(vm.plugins.objects()) { p ->
                        Item(p.getString("name"), if (p.getBoolean("configured")) "Key saved, test to verify" else "Add key in backend .env") {
                            if (p.getBoolean("configured")) TextButton({ vm.act("plugins/${p.getString("id")}/test") }) { Text("Test connection") }
                        }
                    }
                    item {
                        Field("Telegram chat ID", a) { a = it }
                        Field("Message", b) { b = it }
                        Button({ vm.act("plugins/telegram/draft", body("chat_id" to a, "text" to b)); b = "" },
                            enabled = a.isNotBlank() && b.isNotBlank()) { Text("Request approval") }
                    }
                    items(vm.approvals.objects()) { x ->
                        Item("${x.getString("plugin")}: ${x.getString("status")}", x.getString("payload") + "\n" + x.optString("result")) {
                            if (x.getString("status") == "pending") {
                                TextButton({ vm.act("approvals/${x.getInt("id")}/approve") }) { Text("Approve and send") }
                                TextButton({ vm.act("approvals/${x.getInt("id")}/reject") }) { Text("Reject") }
                            }
                        }
                    }
                }
                3 -> {
                    item {
                        Field("Name or note", a) { a = it }
                        Field("Amount in ₹ (income/expense only)", b) { b = it }
                        Row {
                            TextButton({ vm.act("clients", body("name" to a)); a = "" }, enabled = a.isNotBlank()) { Text("Add client") }
                            TextButton({ vm.act("projects", body("name" to a)); a = "" }, enabled = a.isNotBlank()) { Text("Add project") }
                        }
                        Row {
                            for (kind in listOf("income", "expense")) TextButton(
                                { vm.act("transactions", body("kind" to kind, "rupees" to b.toDouble(), "note" to a)); a = ""; b = "" },
                                enabled = (b.toDoubleOrNull() ?: 0.0) > 0) { Text("Add $kind") }
                        }
                    }
                    for (key in listOf("clients", "projects", "transactions"))
                        items(vm.business.optJSONArray(key)?.objects() ?: emptyList()) { r ->
                            if (key == "transactions") Item("${r.getString("kind")} ₹${r.getInt("paise") / 100.0}", r.optString("note"))
                            else Item(r.getString("name"), key.dropLast(1))
                        }
                }
                else -> item {
                    Field("Backend URL", vm.url) { vm.url = it }
                    Field("API token (.env se)", vm.token, secret = true) { vm.token = it }
                    Button({ vm.save() }) { Text("Save and connect") }
                }
            }
        }
    }
}
