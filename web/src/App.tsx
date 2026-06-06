import Map from "react-map-gl/maplibre"
import "maplibre-gl/dist/maplibre-gl.css"
import AppSidebar from "@/components/app-sidebar"
import { SidebarInset, SidebarProvider } from "@/components/ui/sidebar"
import DataMap from "@/components/data-map"
import { Toaster } from "@/components/ui/sonner"
import React from "react"
import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { queryConfig } from "./lib/react-query"

export function App() {
  const [queryClient] = React.useState(
    () =>
      new QueryClient({
        defaultOptions: queryConfig,
      })
  )
  return (
    <div className="flex min-h-svh">
      <QueryClientProvider client={queryClient}>
        <SidebarProvider
          style={
            {
              "--sidebar-width": "30rem",
              "--sidebar-width-mobile": "20rem",
            } as React.CSSProperties
          }
        >
          <AppSidebar text="aa"></AppSidebar>
          <SidebarInset className="overflow-clip">
            <DataMap></DataMap>
          </SidebarInset>
        </SidebarProvider>
      </QueryClientProvider>
    </div>
  )
}

export default App
