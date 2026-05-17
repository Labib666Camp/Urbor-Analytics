<script>
  import { userStore } from '$lib/stores.js';
  import { goto } from '$app/navigation';
  import { LogOut, MapPin, User, Phone, Sprout } from 'lucide-svelte';

  let user = $userStore;

  function logout() {
    userStore.set(null);
    goto('/login');
  }
</script>

<div class="min-h-full bg-slate-950 px-6 pt-14 text-white">
  <h1 class="text-2xl font-bold mb-8">My Profile</h1>

  {#if user}
    <div class="bg-gradient-to-br from-slate-800 to-slate-900 p-6 rounded-3xl border border-slate-700 shadow-xl mb-6 text-center">
      <div class="w-20 h-20 bg-emerald-500 rounded-full mx-auto mb-4 flex items-center justify-center text-2xl font-bold text-slate-900">
        {user.full_name[0]}
      </div>
      <h2 class="text-xl font-bold">{user.full_name}</h2>
      <p class="text-slate-400 text-sm">{user.district}, Bangladesh</p>
    </div>

    <div class="space-y-4">
      
      <div class="glass-card p-4 rounded-2xl flex items-center gap-4">
        <div class="bg-blue-500/20 p-2 rounded-lg text-blue-400"><Phone size={20}/></div>
        <div>
          <p class="text-xs text-slate-400">Phone</p>
          <p class="font-bold tracking-widest">{user.phone_number}</p>
        </div>
      </div>

      <div class="glass-card p-4 rounded-2xl">
        <div class="flex items-center gap-2 mb-3">
          <div class="bg-green-500/20 p-2 rounded-lg text-green-400"><Sprout size={20}/></div>
          <span class="font-bold text-sm">Crops Grown</span>
        </div>
        <div class="flex flex-wrap gap-2">
          {#each user.crops as crop}
            <span class="px-3 py-1 bg-slate-800 rounded-md text-xs border border-slate-700">{crop}</span>
          {/each}
        </div>
      </div>

    </div>

    <button on:click={logout} class="w-full mt-10 bg-red-500/10 text-red-400 py-4 rounded-xl font-bold flex items-center justify-center gap-2 hover:bg-red-500/20 transition-colors">
      <LogOut size={18}/> Log Out
    </button>

  {:else}
    <p>Please log in.</p>
  {/if}
</div>