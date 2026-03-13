from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from django.db.models import Min
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from fuel.models import FuelStation
from fuel.services.geocoding import geocode_us_place, reverse_geocode_us_state
from fuel.services.osrm import osrm_route
from fuel.services.route_sampling import point_at_distance_meters


@dataclass(frozen=True)
class _StopPlan:
    at_meters: float
    state: str
    station: FuelStation


class RouteFuelPlanView(APIView):
    """
    POST input:
      - start: string (place/address within USA)
      - finish: string (place/address within USA)

    Output:
      - route polyline + bbox
      - suggested fuel stops based on cheapest fuel in the state at each stop
      - estimated total fuel spend with mpg=10 and max range=500mi (defaults)
    """

    def post(self, request):
        start = (request.data.get("start") or "").strip()
        finish = (request.data.get("finish") or "").strip()
        if not start or not finish:
            return Response(
                {"detail": "Both 'start' and 'finish' are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        max_range_miles = float(request.data.get("max_range_miles") or 500)
        mpg = float(request.data.get("mpg") or 10)
        if max_range_miles <= 0 or mpg <= 0:
            return Response(
                {"detail": "'max_range_miles' and 'mpg' must be > 0."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Two forward-geocode calls (start + finish), both cached in DB to
        # avoid repeated external lookups for the same inputs.
        start_pt = geocode_us_place(start)
        finish_pt = geocode_us_place(finish)

        # Single OSRM route call for the whole trip (lat/lon -> polyline +
        # distance/duration). We never call the routing API more than once.
        route = osrm_route(start_pt["lat"], start_pt["lon"], finish_pt["lat"], finish_pt["lon"])

        route_distance_m = float(route["distance_m"])
        max_range_m = max_range_miles * 1609.344

        # Plan stops: include a start purchase, then purchases every max
        # range until destination. This works purely from the route metadata
        # (no extra external calls).
        stop_distances_m = [0.0]
        d = max_range_m
        while d < route_distance_m:
            stop_distances_m.append(d)
            d += max_range_m

        stops: list[_StopPlan] = []
        for dist_m in stop_distances_m:
            lat, lon = point_at_distance_meters(route["geometry_points"], dist_m)
            state = reverse_geocode_us_state(lat, lon)

            cheapest = (
                FuelStation.objects.filter(state=state)
                .order_by("retail_price")
                .first()
            )
            if not cheapest:
                return Response(
                    {
                        "detail": f"No fuel prices found for state '{state}'.",
                        "missing_state": state,
                    },
                    status=status.HTTP_422_UNPROCESSABLE_ENTITY,
                )

            stops.append(_StopPlan(at_meters=dist_m, state=state, station=cheapest))

        # Compute cost. We assume you purchase fuel at each stop to cover the
        # next leg. If start==0, we purchase enough to reach next stop (or
        # destination). All prices come from the pre-loaded CSV in SQLite,
        # so no CSV parsing or remote calls happen here.
        legs = []
        total_cost = Decimal("0")

        for idx, stop in enumerate(stops):
            next_dist = route_distance_m if idx == len(stops) - 1 else stops[idx + 1].at_meters
            leg_m = max(0.0, next_dist - stop.at_meters)
            leg_miles = leg_m / 1609.344
            gallons = Decimal(str(leg_miles / mpg))
            price = stop.station.retail_price
            cost = (gallons * price).quantize(Decimal("0.01"))
            total_cost += cost

            legs.append(
                {
                    "at_miles": round(stop.at_meters / 1609.344, 3),
                    "state": stop.state,
                    "station": {
                        "opis_truckstop_id": stop.station.opis_truckstop_id,
                        "truckstop_name": stop.station.truckstop_name,
                        "address": stop.station.address,
                        "city": stop.station.city,
                        "state": stop.station.state,
                        "rack_id": stop.station.rack_id,
                        "retail_price": str(stop.station.retail_price),
                    },
                    "buy_gallons": float(gallons),
                    "estimated_cost_usd": str(cost),
                }
            )

        response = {
            "inputs": {"start": start, "finish": finish},
            "assumptions": {"max_range_miles": max_range_miles, "mpg": mpg},
            "route": {
                "distance_miles": round(route_distance_m / 1609.344, 3),
                "duration_seconds": route["duration_s"],
                "geometry_polyline6": route["geometry_polyline6"],
                "bbox": route["bbox"],
            },
            "fuel_plan": {
                "stops": legs,
                "total_estimated_spend_usd": str(total_cost),
            },
            "external_calls": {
                "geocoding": 2,
                "routing": 1,
                "reverse_geocoding": len(stops),
            },
        }
        return Response(response, status=status.HTTP_200_OK)
