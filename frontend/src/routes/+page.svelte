<script>
  import { onMount } from 'svelte';
  import { get } from 'svelte/store';
  import { goto } from '$app/navigation';
  import { farmStore, weatherStore, lastFetchTime, isCacheValid, userStore, hasLaunched } from '$lib/stores.js';
  import { Bell, MapPin, Plus, Sprout, ChevronRight, Wind, Droplets } from 'lucide-svelte';
  import Splash from '$lib/components/Splash.svelte';

  // --- 1. Auth & Splash Logic ---
  let user = get(userStore);
  
  // Show splash if it hasn't been launched yet
  let showSplash = !get(hasLaunched); 

  function handleSplashFinish() {
    showSplash = false;
    hasLaunched.set(true); // Mark as launched so it doesn't show again on nav
  }
  
  // Redirect if no user
  onMount(() => {
    if (!user) {
      goto('/login');
      return;
    }
  });

  // --- 2. Data Fetching ---
  let loading = get(farmStore).length === 0;
  let farms = [];
  let weather = null;

  // Subscribe to stores
  farmStore.subscribe(val => farms = val);
  weatherStore.subscribe(val => weather = val);

  const LOCATION = { lat: user?.lat || 22.7, lon: user?.lon || 89.1 };

  onMount(async () => {
    if(!user) return; // Wait for redirect

    const lastTime = get(lastFetchTime);
    const hasData = get(farmStore).length > 0;

    // Use Cache if valid
    if (hasData && isCacheValid(lastTime)) {
      loading = false;
      return;
    }

    // Fetch Fresh Data
    try {
      const [farmRes, weatherRes] = await Promise.all([
        fetch(`/api/v1/farms/${user.id}`), 
        fetch(`/api/v1/weather-realtime?lat=${LOCATION.lat}&lon=${LOCATION.lon}`)
        ]);

      if (farmRes.ok) farmStore.set(await farmRes.json());
      
      if (weatherRes.ok) {
        const wData = await weatherRes.json();
        const current = wData.hourly || {};
        weatherStore.set({
          temp: current.temperature_2m?.[0] || 30,
          rain: current.rain?.[0] || 0,
          wind: current.wind_speed_10m?.[0] || 10
        });
      }
      lastFetchTime.set(Date.now());
    } catch (e) { 
      console.error(e); 
    } finally { 
      loading = false; 
    }
  });
</script>

{#if showSplash}
  <Splash onFinish={handleSplashFinish} />
{:else if user}
  <div class="px-6 pt-14 pb-24 bg-[radial-gradient(ellipse_at_top_right,_var(--tw-gradient-stops))] from-emerald-900/20 via-slate-950 to-slate-950 min-h-full">
    
    <header class="flex justify-between items-center mb-8">
      <div>
        <h1 class="text-3xl font-extrabold text-transparent bg-clip-text bg-gradient-to-r from-white to-slate-400">
          Hello, {user.full_name.split(' ')[0]}
        </h1>
        <div class="flex items-center gap-1 text-emerald-400 mt-1">
          <MapPin size={12} fill="currentColor" /> 
          <p class="text-xs font-bold uppercase tracking-wider">{user.district}, BD</p>
        </div>
      </div>
      <div class="relative glass-card p-3 rounded-full hover:bg-white/10 cursor-pointer">
        <Bell size={20} class="text-white" />
      </div>
    </header>

    <div class="relative w-full h-48 bg-gradient-to-br from-blue-600 to-indigo-700 rounded-[2rem] p-6 shadow-2xl mb-10 overflow-hidden group">
       <div class="absolute top-0 right-0 w-32 h-32 bg-white/20 rounded-full blur-2xl -translate-y-10 translate-x-10"></div>
       <div class="relative z-10 flex flex-col justify-between h-full text-white">
        <div class="flex justify-between items-start">
          <div class="bg-white/20 backdrop-blur-md px-3 py-1 rounded-full text-xs font-medium border border-white/10">Today</div>
          <Wind size={24} class="opacity-80" />
        </div>
        <div class="flex items-end gap-4">
          {#if weather}
            <h2 class="text-6xl font-bold tracking-tighter">{weather.temp}°</h2>
            <div class="mb-3 space-y-1">
              <p class="font-bold text-lg leading-none">{weather.rain > 0 ? 'Rainy' : 'Clear Sky'}</p>
              <div class="flex items-center gap-3 text-xs opacity-80 font-medium">
                <span>Rain: {weather.rain}mm</span>
                <span>Wind: {weather.wind}km/h</span>
              </div>
            </div>
          {:else}
             <h2 class="text-4xl">Loading...</h2>
          {/if}
        </div>
      </div>
    </div>

    <section>
      <div class="flex justify-between items-end mb-4 px-1">
        <h3 class="text-sm font-bold text-slate-300 uppercase tracking-widest">My Lands</h3>
        <a href="/analyze" class="text-emerald-400 text-xs font-bold flex items-center gap-1"><Plus size={14}/> Add New</a>
      </div>

      {#if loading}
         <div class="h-20 bg-slate-800/50 rounded-2xl animate-pulse"></div>
      {:else if farms.length === 0}
         <div class="text-center py-8 text-slate-500">No lands yet.</div>
      {:else}
        <div class="flex flex-col gap-3">
          {#each farms as farm}
            <a href={`/farm/${farm.id}`} class="glass-card p-4 rounded-2xl flex items-center justify-between active:scale-95 transition-transform">
              <div class="flex items-center gap-4">
                <div class="w-12 h-12 rounded-2xl bg-emerald-500/10 flex items-center justify-center text-emerald-400">
                  <Sprout size={24} />
                </div>
                <div>
                  <h4 class="font-bold text-slate-100">{farm.farm_name}</h4>
                  <p class="text-xs text-emerald-400">{farm.last_status}</p>
                </div>
              </div>
              <ChevronRight size={20} class="text-slate-600" />
            </a>
          {/each}
        </div>
      {/if}
    </section>
    <div class="h-8"></div>
  </div>
{/if}