<script>
  import { page } from '$app/stores';
  import { onMount } from 'svelte';
  import { get } from 'svelte/store';
  import { ArrowLeft, Lightbulb, Activity, Layers, RefreshCw, Leaf, Droplets, Calendar, LayoutGrid, ChevronRight } from 'lucide-svelte';
  import { farmDetailsCache, isCacheValid } from '$lib/stores.js'; // Import Cache Store
  import Map from '$lib/components/Map.svelte';
  
  const farmId = $page.params.id;
  
  // State
  let data = null;
  let loading = true;
  let error = null;
  let currentView = 'hub'; // 'hub' | 'analytics' | 'advisory' | 'tidal'
  let mapLayer = 'health'; // 'health' (NDVI) | 'salinity' (NDSI)
  
  // Tidal State
  let tidalLoading = false;
  let tidalResults = null;
  let tidalError = null;
  let tidalLayer = 'current'; // 'current' | 'flood'

  // Recovery State
  let recoveryLoading = false;
  let recoveryResults = null;
  let recoveryError = null;

  // --- Data Loading with Caching ---
  async function loadData(forceRefresh = false) {
    loading = true;
    error = null;
    
    try {
      // 1. Check Cache (if not forcing refresh)
      const cache = get(farmDetailsCache);
      const cachedItem = cache[farmId];

      if (!forceRefresh && cachedItem && isCacheValid(cachedItem.timestamp)) {
        console.log("Using Cached Farm Details");
        data = cachedItem.data;
        loading = false;
        return;
      }

      // 2. Fetch from Network
      console.log("Fetching Fresh Details...");
      if (!farmId) return; 
      const res = await fetch(`/api/v1/farm-details/${farmId}`);
      if (!res.ok) throw new Error("Failed to load farm details");
      
      data = await res.json();

      // 3. Save to Cache
      farmDetailsCache.update(current => ({
        ...current,
        [farmId]: { data: data, timestamp: Date.now() }
      }));
      
    } catch (e) { 
      console.error(e);
      error = e.message;
    } finally { 
      loading = false; 
    }
  }

  onMount(() => {
    loadData();
  });

  async function checkTidalStatus() {
    if (!data || !data.profile.boundary_coords) return;
    
    tidalLoading = true;
    tidalError = null;
    
    try {
        const coords = data.profile.boundary_coords;
        const res = await fetch('/api/v1/tidal/analyze', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                coordinates: coords,
                analysis_type: "ALL"
            })
        });

        if (!res.ok) throw new Error(await res.text());
        const json = await res.json();
        tidalResults = json.data;
        
    } catch (e) {
        console.error(e);
        tidalError = e.message || "Tidal Analysis Failed";
    } finally {
        tidalLoading = false;
    }
  }

  async function fetchRecoveryPrediction() {
    if (!data || !data.profile.boundary_coords) return;
    
    recoveryLoading = true;
    recoveryError = null;

    try {
        const coords = data.profile.boundary_coords;
        const res = await fetch('/api/v1/recovery/predict', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                coordinates: coords,
                current_salinity: 12.0 // Default/Mock current salinity
            })
        });

        if (!res.ok) throw new Error(await res.text());
        const json = await res.json();
        recoveryResults = json.data;
        
    } catch (e) {
        console.error(e);
        recoveryError = e.message || "Recovery Prediction Failed";
    } finally {
        recoveryLoading = false;
    }
  }

  // --- Chart Logic ---
  function getChartPath(dataPoints, key, width=100, height=80) {
    if (!dataPoints || dataPoints.length < 2) return "";
    
    const vals = dataPoints.map(d => {
      if (key === 'salinity') return d.salinity || d.salinity_index || 0;
      if (key === 'ndvi') return d.ndvi || d.ndvi_score || 0;
      return 0;
    });

    const max = Math.max(...vals, 0.5) + 0.05; 
    const min = Math.min(...vals, 0.1) - 0.05;
    const range = max - min || 1;

    return dataPoints.map((d, i) => {
      const x = (i / (dataPoints.length - 1)) * width;
      let val = 0;
      if (key === 'salinity') val = d.salinity || d.salinity_index || 0;
      if (key === 'ndvi') val = d.ndvi || d.ndvi_score || 0;
      const normalized = (val - min) / range;
      const y = height - (normalized * (height - 10)) - 5; 
      return `${x},${y}`;
    }).join(" ");
  }
</script>

<div class="min-h-full bg-slate-950 flex flex-col relative pb-20 text-slate-100 font-sans">
  
  <!-- Navigation Header -->
  <div class="p-6 sticky top-0 bg-slate-950/90 backdrop-blur z-30 flex items-center gap-4 border-b border-white/5">
    {#if currentView === 'hub'}
      <a href="/" class="bg-slate-800 p-2 rounded-full text-white hover:bg-slate-700 transition-colors">
        <ArrowLeft size={20} />
      </a>
    {:else}
      <button on:click={() => currentView = 'hub'} class="bg-slate-800 p-2 rounded-full text-white hover:bg-slate-700 transition-colors">
        <ArrowLeft size={20} />
      </button>
    {/if}

    <div class="flex-1 overflow-hidden">
      <h1 class="text-lg font-bold text-white truncate">
        {currentView === 'hub' ? (data ? data.profile.farm_name : 'Loading...') : currentView.charAt(0).toUpperCase() + currentView.slice(1)}
      </h1>
      {#if data && currentView === 'hub'}
        <p class="text-xs text-slate-400">{data.profile.crop_type}</p>
      {/if}
    </div>
    
    <button on:click={() => loadData(true)} class="p-2 text-slate-400 hover:text-white transition-colors {loading ? 'animate-spin' : ''}">
      <RefreshCw size={18}/>
    </button>
  </div>

  {#if loading && !data}
    <div class="flex flex-col items-center justify-center mt-20 gap-4 animate-pulse">
      <div class="w-10 h-10 border-4 border-emerald-500 border-t-transparent rounded-full animate-spin"></div>
      <span class="text-emerald-500 font-medium">Retrieving Satellite Data...</span>
    </div>
  
  {:else if error}
    <div class="p-8 text-center text-red-400 bg-red-900/10 m-4 rounded-xl border border-red-900/50">
      <p class="font-bold mb-2">Error Loading Data</p>
      <p class="text-sm opacity-80">{error}</p>
      <button on:click={() => loadData(true)} class="mt-4 bg-slate-800 px-4 py-2 rounded text-white text-sm">Retry</button>
    </div>

  {:else if data}
    
    <div class="px-6 py-6 flex-1 animate-in fade-in slide-in-from-bottom-4 duration-500">

      <!-- HUB VIEW -->
      {#if currentView === 'hub'}
        <div class="space-y-6">
            <!-- Hero Map -->
            <div class="rounded-2xl overflow-hidden border border-slate-800 h-64 relative shadow-2xl shadow-black/50 group">
                <Map 
                 readOnly={true} 
                 savedCoordinates={data.profile.boundary_coords} 
                 heatmapUrl={data.urls.ndvi} 
                 legendTitle="Current Vegetation (NDVI)"
               />
               <div class="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-slate-950 to-transparent p-4 pt-10 pointer-events-none">
                   <div class="flex items-center gap-2">
                       <span class="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>
                       <span class="text-xs font-bold text-white shadow-black drop-shadow-md">Live Satellite Feed</span>
                   </div>
               </div>
            </div>

            <!-- Quick Status -->
            <div class="bg-gradient-to-br from-slate-900 to-slate-950 p-6 rounded-2xl border border-slate-800 shadow-xl flex justify-between items-center">
                <div>
                  <p class="text-slate-400 text-xs uppercase tracking-wider font-bold">Health Status</p>
                  <h2 class="text-2xl font-bold text-white mt-1">{data.profile.last_status || 'Unknown'}</h2>
                </div>
                <div class="bg-slate-800 p-3 rounded-xl text-emerald-400">
                  <Activity size={24} />
                </div>
            </div>

            <!-- Feature Grid -->
            <div>
                <h3 class="text-slate-400 text-xs font-bold uppercase tracking-widest mb-3 ml-1">Tools</h3>
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    
                    <button on:click={() => currentView = 'analytics'} class="bg-slate-900 hover:bg-slate-800 p-4 rounded-xl border border-slate-800 transition-all text-left flex items-start justify-between group">
                        <div>
                            <div class="bg-emerald-500/10 w-fit p-2 rounded-lg text-emerald-400 mb-3 group-hover:scale-110 transition-transform">
                                <Activity size={20} />
                            </div>
                            <span class="block font-bold text-slate-200">Analytics</span>
                            <span class="text-xs text-slate-500">Crop Health & Salinity</span>
                        </div>
                        <ChevronRight size={16} class="text-slate-600 group-hover:text-white transition-colors"/>
                    </button>

                    <button on:click={() => currentView = 'advisory'} class="bg-slate-900 hover:bg-slate-800 p-4 rounded-xl border border-slate-800 transition-all text-left flex items-start justify-between group">
                        <div>
                            <div class="bg-orange-500/10 w-fit p-2 rounded-lg text-orange-400 mb-3 group-hover:scale-110 transition-transform">
                                <Lightbulb size={20} />
                            </div>
                            <span class="block font-bold text-slate-200">Advisory</span>
                            <span class="text-xs text-slate-500">AI Farming Assistant</span>
                        </div>
                         <ChevronRight size={16} class="text-slate-600 group-hover:text-white transition-colors"/>
                    </button>


                    <button on:click={() => currentView = 'tidal'} class="bg-slate-900 hover:bg-slate-800 p-4 rounded-xl border border-slate-800 transition-all text-left flex items-start justify-between group">
                        <div>
                            <div class="bg-blue-500/10 w-fit p-2 rounded-lg text-blue-400 mb-3 group-hover:scale-110 transition-transform">
                                <Droplets size={20} />
                            </div>
                            <span class="block font-bold text-slate-200">Tidal Monitor</span>
                            <span class="text-xs text-slate-500">Flood Risk & Embankments</span>
                        </div>
                         <ChevronRight size={16} class="text-slate-600 group-hover:text-white transition-colors"/>
                    </button>

                    <button on:click={() => { currentView = 'recovery'; fetchRecoveryPrediction(); }} class="bg-slate-900 hover:bg-slate-800 p-4 rounded-xl border border-slate-800 transition-all text-left flex items-start justify-between group">
                        <div>
                            <div class="bg-amber-500/10 w-fit p-2 rounded-lg text-amber-400 mb-3 group-hover:scale-110 transition-transform">
                                <RefreshCw size={20} />
                            </div>
                            <span class="block font-bold text-slate-200">Soil Recovery</span>
                            <span class="text-xs text-slate-500">Timeline & Treatments</span>
                        </div>
                         <ChevronRight size={16} class="text-slate-600 group-hover:text-white transition-colors"/>
                    </button>

                </div>
            </div>
        </div>

      <!-- ANALYTICS VIEW -->
      {:else if currentView === 'analytics'}
        <div class="space-y-3">
          <div class="flex bg-slate-900 p-1 rounded-lg border border-slate-800">
            <button 
              on:click={() => mapLayer = 'health'} 
              class="flex-1 py-1.5 text-xs font-bold rounded-md flex items-center justify-center gap-2 transition-all {mapLayer === 'health' ? 'bg-emerald-500/20 text-emerald-400' : 'text-slate-500 hover:text-slate-300'}"
            >
              <Leaf size={14}/> Crop Health
            </button>
            <button 
              on:click={() => mapLayer = 'salinity'} 
              class="flex-1 py-1.5 text-xs font-bold rounded-md flex items-center justify-center gap-2 transition-all {mapLayer === 'salinity' ? 'bg-orange-500/20 text-orange-400' : 'text-slate-500 hover:text-slate-300'}"
            >
              <Droplets size={14}/> Salinity
            </button>
          </div>

          <div class="rounded-2xl overflow-hidden border border-slate-800 h-64 relative shadow-lg bg-slate-900 group">
             <Map 
              readOnly={true} 
              savedCoordinates={data.profile.boundary_coords} 
              heatmapUrl={mapLayer === 'health' ? data.urls.ndvi : data.urls.salinity} 
            />
             
             <div class="absolute bottom-2 left-2 bg-slate-950/80 backdrop-blur-md px-3 py-2 rounded-lg text-[10px] border border-white/10 z-10 shadow-xl">
               <span class="block mb-1 font-bold text-slate-300">{mapLayer === 'health' ? 'NDVI Index' : 'Salinity (NDSI)'}</span>
               <div class="flex items-center gap-2">
                 <div class="w-20 h-2 rounded-full bg-gradient-to-r {mapLayer === 'health' ? 'from-red-500 via-yellow-400 to-green-500' : 'from-green-500 via-yellow-400 to-red-500'}"></div>
               </div>
               <div class="flex justify-between text-[9px] text-slate-500 mt-1 font-medium">
                 <span>{mapLayer === 'health' ? 'Stress' : 'Safe'}</span>
                 <span>{mapLayer === 'health' ? 'Good' : 'High'}</span>
               </div>
             </div>
          </div>

          <!-- Charts -->
          <div class="bg-slate-900 p-5 rounded-2xl border border-slate-800 shadow-xl mt-4">
            <div class="flex items-center justify-between mb-2">
              <h3 class="text-slate-200 font-bold flex items-center gap-2 text-sm">
                <Layers size={16} class="text-blue-400"/> Salinity Forecast
              </h3>
              {#if data.forecast?.salinity_meta}
                <div class="flex items-center gap-2">
                  <span class="text-[10px] text-slate-400 hidden sm:block">{data.forecast.salinity_meta.text}</span>
                  <span class="text-[10px] px-2 py-0.5 rounded-full font-bold {data.forecast.salinity_meta.conf > 70 ? 'bg-emerald-500/10 text-emerald-400' : 'bg-orange-500/10 text-orange-400'}">
                    {data.forecast.salinity_meta.conf}% Conf.
                  </span>
                </div>
              {/if}
            </div>
            
            <div class="h-32 w-full relative flex">
               <div class="w-[75%] h-full relative border-r border-slate-700 border-dashed">
                  <span class="absolute top-2 left-2 text-[8px] text-slate-600 font-bold tracking-widest">HISTORY</span>
                  <svg viewBox="0 0 100 80" preserveAspectRatio="none" class="w-full h-full overflow-visible">
                      <polyline 
                          points={getChartPath(data.history, 'salinity')} 
                          fill="none" 
                          stroke="#60a5fa" 
                          stroke-width="2" 
                          stroke-linejoin="round"
                      />
                  </svg>
               </div>
               <div class="w-[25%] h-full relative bg-blue-500/5">
                  <span class="absolute top-2 right-2 text-[8px] text-blue-500/50 font-bold tracking-widest">AI</span>
                  <svg viewBox="0 0 100 80" preserveAspectRatio="none" class="w-full h-full overflow-visible">
                      <polyline 
                          points={getChartPath(data.forecast.salinity, 'salinity')} 
                          fill="none" 
                          stroke="#60a5fa" 
                          stroke-width="2" 
                          stroke-dasharray="4" 
                          stroke-linejoin="round"
                      />
                  </svg>
               </div>
            </div>
            <div class="flex justify-between text-[10px] text-slate-500 mt-2 font-mono">
              <span>3 Months Ago</span>
              <span>Today</span>
              <span>+30 Days</span>
            </div>
          </div>

          <div class="bg-slate-900 p-5 rounded-2xl border border-slate-800 shadow-xl mt-4">
             <div class="flex items-center justify-between mb-2">
               <h3 class="text-slate-200 font-bold flex items-center gap-2 text-sm">
                 <Activity size={16} class="text-emerald-400"/> Health Forecast
               </h3>
               {#if data.forecast?.ndvi_meta}
                 <div class="flex items-center gap-2">
                   <span class="text-[10px] px-2 py-0.5 rounded-full font-bold {data.forecast.ndvi_meta.conf > 70 ? 'bg-emerald-500/10 text-emerald-400' : 'bg-orange-500/10 text-orange-400'}">
                     {data.forecast.ndvi_meta.conf}% Conf.
                   </span>
                 </div>
               {/if}
             </div>
             
             <div class="h-32 w-full relative flex">
                <div class="w-[75%] h-full relative border-r border-slate-700 border-dashed">
                   <svg viewBox="0 0 100 80" preserveAspectRatio="none" class="w-full h-full overflow-visible">
                       <polyline 
                           points={getChartPath(data.history, 'ndvi')} 
                           fill="none" 
                           stroke="#34d399" 
                           stroke-width="2" 
                           stroke-linejoin="round"
                       />
                   </svg>
                </div>
                <div class="w-[25%] h-full relative bg-emerald-500/5">
                   <svg viewBox="0 0 100 80" preserveAspectRatio="none" class="w-full h-full overflow-visible">
                       <polyline 
                           points={getChartPath(data.forecast.ndvi, 'ndvi')} 
                           fill="none" 
                           stroke="#34d399" 
                           stroke-width="2" 
                           stroke-dasharray="4"
                       />
                   </svg>
                </div>
             </div>
          </div>

        </div>

      <!-- ADVISORY VIEW -->
      {:else if currentView === 'advisory'}
        
        <div class="space-y-4">
          <h3 class="text-slate-300 font-bold text-sm uppercase tracking-wide px-1">Consultation Logs</h3>
          
          {#if data.history && data.history.length > 0}
            <!-- Show Newest First -->
            {#each [...data.history].reverse().slice(0, 10) as log}
               {#if log.ai_advice} <div class="glass-panel p-5 rounded-2xl border border-white/5 relative overflow-hidden group">
                    <div class="absolute left-0 top-0 bottom-0 w-1 {log.salinity_index > 0.4 ? 'bg-orange-500' : 'bg-emerald-500'}"></div>
                    
                    <div class="flex items-center gap-2 mb-3">
                      <div class="bg-slate-800 p-1.5 rounded-lg text-slate-400"><Calendar size={14}/></div>
                      <span class="text-xs text-slate-400 font-mono">
                        {log.date || new Date(log.created_at).toLocaleDateString()}
                      </span>
                    </div>

                    <div class="flex gap-4 mb-3 text-xs border-b border-white/5 pb-3">
                      <div>
                        <span class="text-slate-500 block">Salinity</span>
                        <span class="font-bold text-slate-200">{(log.salinity || log.salinity_index || 0).toFixed(2)}</span>
                      </div>
                      <div>
                        <span class="text-slate-500 block">NDVI</span>
                        <span class="font-bold text-slate-200">{(log.ndvi || log.ndvi_score || 0).toFixed(2)}</span>
                      </div>
                    </div>

                    <div class="prose prose-invert prose-sm text-sm text-slate-300 leading-relaxed bg-slate-950/30 p-3 rounded-lg border border-white/5">
                      {@html log.ai_advice.replace(/\n/g, '<br>').replace(/\*\*(.*?)\*\*/g, '<strong class="text-emerald-400">$1</strong>')}
                    </div>
                 </div>
               {/if}
            {/each}
          {:else}
            <div class="text-center py-10 border border-dashed border-slate-800 rounded-xl">
              <p class="text-slate-500 text-sm">No historical data available yet.</p>
            </div>
          {/if}
        </div>

      <!-- TIDAL VIEW -->
      {:else if currentView === 'tidal'}
        
        <div class="space-y-4">
            <div class="bg-blue-900/20 p-5 rounded-2xl border border-blue-500/30">
                <div class="flex justify-between items-center mb-4">
                    <div>
                        <h3 class="text-blue-200 font-bold text-lg flex items-center gap-2">
                             <Droplets size={20}/> Tidal Intrusion Monitor
                        </h3>
                        <p class="text-xs text-blue-400 mt-1">Real-time Sentinel-1 & 2 Analysis</p>
                    </div>
                    
                    {#if !tidalResults && !tidalLoading}
                        <button 
                            on:click={checkTidalStatus}
                            class="bg-blue-600 hover:bg-blue-500 text-white px-4 py-2 rounded-lg text-sm font-bold shadow-lg shadow-blue-900/40 transition-all active:scale-95"
                        >
                            Run Analysis
                        </button>
                    {/if}
                </div>

                {#if tidalLoading}
                    <div class="flex flex-col items-center justify-center py-10 gap-3">
                        <div class="w-8 h-8 border-4 border-blue-500 border-t-transparent rounded-full animate-spin"></div>
                        <span class="text-blue-400 text-xs animate-pulse">Processing Advanced Satellite Models...</span>
                    </div>
                {:else if tidalError}
                     <div class="p-4 bg-red-900/30 border border-red-500/50 rounded-xl text-red-200 text-sm">
                        <p class="font-bold">Analysis Failed</p>
                        <p class="opacity-80 text-xs">{tidalError}</p>
                     </div>
                {:else if tidalResults}
                    <!-- Results UI -->
                    <div class="space-y-4 animate-in fade-in slide-in-from-bottom-4">
                        
                        <!-- Risk Score & Alerts -->
                        {#if tidalResults.alerts}
                            <div class="grid grid-cols-2 gap-3">
                                <div class="bg-slate-900 p-4 rounded-xl border border-slate-800 relative overflow-hidden">
                                     <div class="absolute top-0 right-0 p-2 opacity-10">
                                        <Activity size={48} />
                                     </div>
                                     <span class="text-xs text-slate-500 uppercase font-bold">Flood Risk Score</span>
                                     <div class="flex items-end gap-2 mt-1">
                                         <span class="text-3xl font-bold {tidalResults.alerts.risk_score > 60 ? 'text-red-400' : 'text-emerald-400'}">
                                             {tidalResults.alerts.risk_score}
                                         </span>
                                         <span class="text-slate-500 text-sm mb-1">/ 100</span>
                                     </div>
                                     <div class="w-full bg-slate-800 h-1.5 rounded-full mt-2 overflow-hidden">
                                         <div class="h-full {tidalResults.alerts.risk_score > 60 ? 'bg-red-500' : 'bg-emerald-500'}" style="width: {tidalResults.alerts.risk_score}%"></div>
                                     </div>
                                </div>
                                
                                <div class="bg-slate-900 p-4 rounded-xl border border-slate-800">
                                     <span class="text-xs text-slate-500 uppercase font-bold">Next High Tide</span>
                                     <div class="text-xl font-bold text-blue-200 mt-1">
                                         {tidalResults.alerts.next_high_tide.split(' ')[1]}
                                     </div>
                                     <div class="text-[10px] text-slate-500">
                                        Height: {tidalResults.alerts.details.tide_height} • {tidalResults.alerts.details.moon_phase}
                                     </div>
                                </div>
                            </div>
                        {/if}

                        <!-- Map Layer Toggle -->
                        <div class="flex bg-slate-900 p-1 rounded-lg border border-slate-800">
                            <button 
                              on:click={() => tidalLayer = 'current'} 
                              class="flex-1 py-1.5 text-xs font-bold rounded-md flex items-center justify-center gap-2 transition-all {tidalLayer === 'current' ? 'bg-blue-500/20 text-blue-400' : 'text-slate-500 hover:text-slate-300'}"
                            >
                              <Droplets size={14}/> Current Water
                            </button>
                            <button 
                              on:click={() => tidalLayer = 'flood'} 
                              class="flex-1 py-1.5 text-xs font-bold rounded-md flex items-center justify-center gap-2 transition-all {tidalLayer === 'flood' ? 'bg-red-500/20 text-red-400' : 'text-slate-500 hover:text-slate-300'}"
                            >
                              <Activity size={14}/> Simulated Flood
                            </button>
                         </div>

                        <!-- Map with Dynamic Layer -->
                        <div class="rounded-xl overflow-hidden border border-blue-500/30 h-64 relative shadow-lg">
                             <Map 
                              readOnly={true} 
                              savedCoordinates={data.profile.boundary_coords} 
                              heatmapUrl={tidalLayer === 'current' ? tidalResults.water_extent?.tile_url : tidalResults.flood_model?.tile_url} 
                              legendTitle={tidalLayer === 'current' ? "Water Mask (Sentinel-1)" : "Simulated Flood (+2m Surge)"}
                              polygonColor={tidalLayer === 'current' ? "#3b82f6" : "#ef4444"}
                            />
                        </div>

                        <!-- Status Cards -->
                        <div class="grid grid-cols-1 gap-3">
                            <!-- Embankment Status -->
                            {#if tidalResults.embankment_status}
                                <div class="bg-slate-900 p-4 rounded-xl border border-slate-800 flex items-center gap-4 relative overflow-hidden">
                                     <div class="absolute inset-y-0 left-0 w-1 {tidalResults.embankment_status.status === 'WARNING' ? 'bg-red-500' : 'bg-green-500'}"></div>
                                     
                                    <div class="bg-slate-800 p-3 rounded-full {tidalResults.embankment_status.status === 'WARNING' ? 'text-red-400' : 'text-green-400'}">
                                        <Activity size={20} />
                                    </div>
                                    <div>
                                        <span class="text-xs text-slate-500 uppercase font-bold">Embankment Health</span>
                                        <div class="{tidalResults.embankment_status.status === 'WARNING' ? 'text-red-400' : 'text-green-400'} font-bold text-sm">
                                            {tidalResults.embankment_status.status}
                                        </div>
                                        <div class="text-[10px] text-slate-400 leading-tight mt-1">
                                            {tidalResults.embankment_status.details}
                                        </div>
                                    </div>
                                </div>
                            {/if}
                        </div>

                    </div>
                {/if}
            </div>
        </div>
      {:else if currentView === 'recovery'}
        <div class="space-y-4">
             <div class="bg-amber-900/10 p-5 rounded-2xl border border-amber-500/20">
                <div class="flex items-center gap-3 mb-4">
                    <div class="bg-amber-500/20 p-2 rounded-lg text-amber-400">
                        <RefreshCw size={24}/>
                    </div>
                    <div>
                        <h3 class="text-amber-200 font-bold text-lg">Soil Recovery Simulator</h3>
                        <p class="text-xs text-amber-400/80">Physics-based Salinity Leaching Model</p>
                    </div>
                </div>

                {#if recoveryLoading}
                    <div class="flex flex-col items-center justify-center py-10 gap-3">
                        <div class="w-8 h-8 border-4 border-amber-500 border-t-transparent rounded-full animate-spin"></div>
                        <span class="text-amber-400 text-xs animate-pulse">Running Physics Simulation...</span>
                    </div>
                {:else if recoveryError}
                     <div class="p-4 bg-red-900/30 border border-red-500/50 rounded-xl text-red-200 text-sm">
                        <p class="font-bold">Simulation Failed</p>
                        <p class="opacity-80 text-xs">{recoveryError}</p>
                     </div>
                {:else if recoveryResults}
                    <div class="space-y-4 animate-in fade-in slide-in-from-bottom-4">
                        
                        <!-- Top Stats -->
                        <div class="grid grid-cols-2 gap-3">
                            <div class="bg-slate-900 p-4 rounded-xl border border-slate-800">
                                <span class="text-xs text-slate-500 uppercase font-bold">Est. Recovery</span>
                                <div class="text-2xl font-bold text-white mt-1">
                                    {recoveryResults.days_to_recovery} <span class="text-sm text-slate-500 font-normal">Days</span>
                                </div>
                                <div class="text-[10px] text-slate-500 mt-1">
                                    Target: &lt; 2 dS/m
                                </div>
                            </div>
                            <div class="bg-slate-900 p-4 rounded-xl border border-slate-800">
                                <span class="text-xs text-slate-500 uppercase font-bold">Soil Type</span>
                                <div class="text-2xl font-bold text-white mt-1">
                                    {recoveryResults.soil_type}
                                </div>
                                <div class="text-[10px] text-slate-500 mt-1">
                                    Clay Content: {recoveryResults.clay_content}%
                                </div>
                            </div>
                        </div>

                        <!-- Recovery Chart -->
                        <div class="bg-slate-900 p-5 rounded-xl border border-slate-800 relative">
                            <h4 class="text-xs font-bold text-slate-400 uppercase tracking-widest mb-4">Salinity Drop Forecast</h4>
                            
                            <div class="h-40 w-full relative flex items-end gap-1">
                                {#each recoveryResults.timeline.filter((_, i) => i % 5 === 0) as point}
                                    <div class="flex-1 bg-amber-500/20 rounded-t-sm relative group" style="height: {(point.salinity / 15) * 100}%">
                                        <div class="absolute bottom-full left-1/2 -translate-x-1/2 mb-1 bg-slate-800 text-white text-[10px] px-1 rounded opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap z-10">
                                            Day {point.day}: {point.salinity} dS/m
                                        </div>
                                    </div>
                                {/each}
                                <!-- Target Line -->
                                <div class="absolute left-0 right-0 border-t border-dashed border-green-500/50" style="bottom: {(2 / 15) * 100}%"></div>
                                <span class="absolute right-0 -bottom-5 text-[10px] text-green-500">Target (2 dS/m)</span>
                            </div>
                            <div class="flex justify-between text-[10px] text-slate-600 mt-2 font-mono uppercase">
                                <span>Day 0</span>
                                <span>Day 60</span>
                                <span>Day 120</span>
                            </div>
                        </div>

                        <!-- Recommendations -->
                        <div class="space-y-2">
                            <h4 class="text-xs font-bold text-slate-400 uppercase tracking-widest ml-1">AI Recommendations</h4>
                            {#each recoveryResults.recommendations as rec}
                                <div class="bg-slate-900 p-3 rounded-xl border border-slate-800 flex gap-3">
                                    <div class="bg-emerald-500/10 p-2 rounded-lg h-fit text-emerald-400">
                                       <Leaf size={16}/>
                                    </div>
                                    <div>
                                        <h5 class="font-bold text-slate-200 text-sm">{rec.title}</h5>
                                        <p class="text-xs text-slate-400 mt-0.5">{rec.desc}</p>
                                    </div>
                                </div>
                            {/each}
                        </div>

                    </div>
                {/if}

             </div>
        </div>
      {/if}
      
    </div>
  {/if}
</div>