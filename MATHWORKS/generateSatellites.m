% generateSatellites(N)
% Can be used as a black box function. DO NOT MODIFY.
% Returns a table with N synthetic satellite records (circular orbits).
% Fields: ID, AltitudeKm, Inclination (deg), RAAN (deg), TrueAnomaly (deg), SizeM
function sats = generateSatellites(N)
% ID
ID = (1:N)';

% Altitude: mostly 300-2000 km, peak around 600 km
AltitudeKm = round(300 + 1700*betarnd(2, 5, N, 1));
% 3% are decaying objects at very low altitude
decaying = rand(N,1) < 0.03;
AltitudeKm(decaying) = round(150 + 100*rand(sum(decaying), 1));

% Inclination: satellites sit in typical constellation "shells"
shells = [5; 30; 43; 53; 70; 88; 98];
Inclination = shells(randi(numel(shells), N, 1));

% Where the orbit and the satellite sit around the Earth: uniform
RAAN        = 360*rand(N,1);
TrueAnomaly = 360*rand(N,1);

% Physical size: 1-10 m
SizeM = round(1 + 9*rand(N,1), 1);

sats = table(ID, AltitudeKm, Inclination, RAAN, TrueAnomaly, SizeM);
end
