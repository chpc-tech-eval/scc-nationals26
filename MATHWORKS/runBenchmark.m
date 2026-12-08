% runBenchmark(N)
% Generates N satellites, runs the screening function, times it,
% reports throughput, and prints reason-code counts for correctness checking.
%
% Default: the serial engine, checkSkyContamination_serial.
% To use a parallel engine, comment out the SERIAL block and uncomment the
% PARALLEL block below. Only the pool start and the function call change;
% everything else (seed, timing, output format) stays the same.
function results = runBenchmark(N)
if nargin < 1
    N = 1e4; % default 10k
end
rng(2026); % fixed seed. Do not change.

fprintf('Generating %d satellite records...\n', N);
sats = generateSatellites(N);

% screen is a function handle: it holds whichever screening function is
% chosen below, so screen(sats) calls that function. Only this choice
% changes between modes; the timed call further down stays the same.

% ===================== SERIAL (default) =====================
screen = @checkSkyContamination_serial;
% ============================================================

% ===================== PARALLEL =============================
% Uncomment this block (and comment out the SERIAL block above) to run
% the parallel. The pool is started HERE, before tic, so pool
% start-up time is not counted.
%
% Example of starting a parallel pool. 
% if isempty(gcp('nocreate'))
%     parpool('Processes', 8);   % set the worker count for your node
% end
% screen = @checkSkyContamination_parallel;
% ============================================================

% Keep this line unchanged: the run log must match the required format
fprintf('Running screening engine...\n');
tic;
[ruins, reasonCodes, score] = screen(sats);
elapsed = toc;
throughput = N / elapsed;
numRuins = sum(ruins);
fprintf('Elapsed: %.3f s, Throughput: %.1f satellites/s, Ruining: %d (%.3f%%)\n', ...
    elapsed, throughput, numRuins, 100 * numRuins/N);

% Correctness check: these counts must match the reference run for the same N
codes = {'DECAYED','NO_COVERAGE','IN_SHADOW','BELOW_HORIZON', ...
         'OUTSIDE_FIELD','TOO_FAINT','RUINS_OBSERVATION'};
fprintf('Reason codes:');
for k = 1:numel(codes)
    fprintf(' %s=%d', codes{k}, sum(strcmp(reasonCodes, codes{k})));
end
fprintf('\n');

results.N = N;
results.elapsed = elapsed;
results.throughput = throughput;
results.ruins = ruins;
results.reasonCodes = reasonCodes;
results.score = score;
end
