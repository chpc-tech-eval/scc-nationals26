% skyPosition(altitudeKm, inclination, raan, trueAnomaly)
% DO NOT MODIFY. You must use this function to locate satellites.
%
% Returns where satellites appear in the sky above Sutherland at the
% observation time (22:00 SAST, 1 Dec 2026).
%
% Inputs:  scalars, or column vectors of equal length (one row per satellite)
% Outputs: az (deg), el (deg), rangeKm (km), same size as the inputs
function [az, el, rangeKm] = skyPosition(altitudeKm, inclination, raan, trueAnomaly)
Re      = 6378137;                          % Earth radius (m)
epoch   = datetime(2026,12,1,0,0,0);        % time the orbits are given at (UTC)
obsTime = datetime(2026,12,1,20,0,0);       % observation time (UTC)
siteLLA = [-32.38, 20.81, 1798];            % Sutherland observatory [lat lon alt(m)]

n = numel(altitudeKm);
a = Re + altitudeKm(:)*1000;                % orbit radius (m), circular orbits

% Satellite positions at obsTime (inertial frame), one column per satellite
r = propagateOrbit(obsTime, a, 0, inclination(:), raan(:), 0, trueAnomaly(:), ...
    PropModel="two-body-keplerian", Epoch=epoch);
r = reshape(r, 3, n)';                      % n-by-3

% Convert to azimuth, elevation, range as seen from the observatory
aer = eci2aer(r, repmat(datevec(obsTime), n, 1), repmat(siteLLA, n, 1));

az      = reshape(aer(:,1), size(altitudeKm));
el      = reshape(aer(:,2), size(altitudeKm));
rangeKm = reshape(aer(:,3)/1000, size(altitudeKm));
end
