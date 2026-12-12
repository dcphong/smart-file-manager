<script setup lang="ts">
import { useQuery } from "@tanstack/vue-query";
import { FolderKanban, CheckCircle2, AlertCircle } from "lucide-vue-next";

interface HealthResponse {
  status: string;
  root_dir: string;
}

const { data, isPending, isError } = useQuery<HealthResponse>({
  queryKey: ["health"],
  queryFn: async () => {
    const res = await fetch("/api/health");
    if (!res.ok) throw new Error("API offline");
    return res.json();
  }
});
</script>

<template>
  <main
    class="min-h-screen bg-zinc-950 text-zinc-100 flex items-center justify-center p-6"
  >
    <div
      class="max-w-md w-full rounded-xl border border-zinc-800 bg-zinc-900 p-6 space-y-4"
    >
      <div class="flex items-center gap-3">
        <FolderKanban class="w-6 h-6 text-indigo-400" />
        <h1 class="text-lg font-semibold">Smart File Manager</h1>
      </div>

      <div v-if="isPending" class="text-sm text-zinc-400">
        Đang kết nối tới Backend...
      </div>

      <div
        v-else-if="isError"
        class="flex items-center gap-2 text-sm text-rose-400"
      >
        <AlertCircle class="w-4 h-4" />
        <span>Không kết nối được FastAPI (cổng 8000)</span>
      </div>

      <div v-else class="space-y-2 text-sm">
        <div class="flex items-center gap-2 text-emerald-400">
          <CheckCircle2 class="w-4 h-4" />
          <span>Backend status: {{ data?.status }}</span>
        </div>
        <p class="text-xs text-zinc-400 break-all">
          Root dir: {{ data?.root_dir }}
        </p>
      </div>
    </div>
  </main>
</template>
