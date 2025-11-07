#!/usr/bin/perl

# Versión con soporte Odoo 10
use Socket;
use IO::Socket;
use feature "switch";
# use warnings;
# no warnings 'experimental::smartmatch';

sub parse_form {
    my $data = $_[0];
    my %data;
    foreach (split /&/, $data) {
        my ($key, $val) = split /=/;
        $val =~ s/\+/ /g if ($val);
        $val =~ s/%(..)/chr(hex($1))/eg if ($val);
        $data{$key} = $val;
    }
    return %data;
}

# Setup and create socket
my $port = 8069;
my $server = new IO::Socket::INET(Proto => 'tcp',
                                  LocalPort => $port,
                                  Listen => SOMAXCONN,
                                  Reuse => 1);
$server or die "Unable to create server socket: $!" ;
my $dir = "/opt/maintenance";
my $log = "/tmp/writeaena.log";

# Await requests and handle them as they arrive
while (my $client = $server->accept()) {
    $client->autoflush(1);
    my %request = ();
    my %data;

    {
	#-------- Read Request ---------------
        local $/ = Socket::CRLF;
        while (<$client>) {
	    # print "raw: $_";
            chomp;
            if (/\s*(\w+)\s*([^\s]+)\s*HTTP\/(\d.\d)/) { # Main http request
                $request{METHOD} = uc $1;
                $request{URL} = $2;
                $request{HTTP_VERSION} = $3;
		next if ($request{URL} =~ /favicon/ || $request{URL} =~ /scan_item_success/); # Fran: nos saltamos las peticiones a favicon
            } elsif (/:/) { # Standard headers
                (my $type, my $val) = split /:/, $_, 2;
                $type =~ s/^\s+//;
                foreach ($type, $val) {
                        s/^\s+//;
                        s/\s+$//;
                }
                $request{lc $type} = $val;
            } elsif (/^$/) { # Llenamos con el POST data
                read($client, $request{CONTENT}, $request{'content-length'})
                    if defined $request{'content-length'};
                last;
            }
        }
    }

    #-------- SORT OUT METHOD  ---------------
    $method = $request{METHOD};
    # print "El metodo es: $method\n";
    if ($method eq 'GET') {
        if ($request{URL} =~ /(.*)\?(.*)/) {
                $request{URL} = $1;
                $request{CONTENT} = $2;
                %data = parse_form($request{CONTENT});
        } else {
                %data = ();
        }
        $data{"_method"} = "GET";
    } elsif ($method eq 'POST') {
        %data = parse_form($request{CONTENT});
        $data{"_method"} = "POST";
    } elsif ($method eq 'OPTIONS') {
        %data = parse_form($request{CONTENT});
	print $client "HTTP/1.1 200 OK", Socket::CRLF;
	print $client "Access-Control-Allow-Origin: *", Socket::CRLF;
	print $client "Access-Control-Allow-Methods: POST", Socket::CRLF;
	print $client "Access-Control-Allow-Headers: Origin, X-Requested-With, Content-Type, Accept, X-Debug-Mode", Socket::CRLF;
	print $client Socket::CRLF;
	next;
    } else {
        $data{"_method"} = "ERROR";
    }

    # Enviar cabeceras iniciales
    print $client "HTTP/1.1 200 OK", Socket::CRLF;
    print $client "Access-Control-Allow-Origin: *", Socket::CRLF;
    $data{"_status"} = "200";

    # Mirar URL
    my $uri = "$request{URL}";
    given ($uri) {
	when (/weighting_read_kg/) {
	    # Matamos algun proceso de bascula si queda
	    my @pids = `/bin/ps ax | /bin/grep $dir/scale.pl | /bin/grep -v grep | /usr/bin/awk {'print \$1'}`;
	    my $procesos = @pids;
	    if ($procesos > 0) {
		foreach $pid(@pids) {
		    `kill -9 $pid`;
		}
	    }
	    print $client "Content-type: application/json", Socket::CRLF;
	    print $client Socket::CRLF;
	    my $peso = `$dir/scale.pl`;
	    $peso = "0.000" if (!$peso);
	    print $client "$data{jsonp}({\"result\" : $peso})";
	    #last;
        }
	when (/weighting_/) {
	    print $client "Content-type: application/json", Socket::CRLF;
	    print $client Socket::CRLF;
	}
	when (/savia/) {
	    print $client "Content-type: text/html", Socket::CRLF;
	    print $client Socket::CRLF;
	    my $post = $request{CONTENT};
	    `$dir/writeAena.pl "$post"`;
	}
	when (/open_cashbox/) {
	    print $client "Content-type: application/json", Socket::CRLF;
	    print $client Socket::CRLF;
	    `$dir/opendrawer.sh`;
	}
	when (/codnac/) {
	    print $client "Content-type: text/html", Socket::CRLF;
	    print $client Socket::CRLF;
	    my $country = `$dir/codnac.pl "$data{tecleo}"`;
	    print $client "$country";
	}
	when (/manager/) {
	    print $client `$dir/saviaManager.cgi $data{action} $data{nombre} $data{valor}`;
	}
	when (/ticket/) {
	    print $client "Content-type: text/html", Socket::CRLF;
	    print $client Socket::CRLF;
	    print $client `$dir/ticket.pl $data{action} $data{database} $data{nombre}`;
	}
	when (/datafono/) {
	    print $client "Content-type: text/html", Socket::CRLF;
	    print $client Socket::CRLF;
	    print $client `$dir/tcpserver.pl $data{action} $data{cantidad} $data{database} $data{ticket}`;
	}
	when (/backupTransacciones/) {
	    print $client "Content-type: text/html", Socket::CRLF;
	    print $client Socket::CRLF;
	    print $client `$dir/backupTransacciones.sh`;
	}
	when (/hello/) {
	    print $client "Content-type: text/html", Socket::CRLF;
	    print $client Socket::CRLF;
	    print $client "ping";
	    # print "pasamos por el hello\n";
	}
	when (/handshake/) {
	    print $client "Content-type: application/json", Socket::CRLF;
	    print $client Socket::CRLF;
	    @jsonid = split(/\"id\"/, $request{CONTENT});
	    $jsonid = $jsonid[1];
	    $jsonid =~ s/\D//g;
	    print $client "{\"result\": true, \"id\": $jsonid, \"jsonrpc\": \"2.0\"}";
	}
	when (/status_json/) {
	    print $client "Content-type: application/json", Socket::CRLF;
	    print $client Socket::CRLF;
	    @jsonid = split(/\"id\"/, $request{CONTENT});
	    $jsonid = $jsonid[1];
	    $jsonid =~ s/\D//g;
	    print $client "{\"result\": {\"scanner\": {\"status\": \"disconnected\", \"messages\": []}, \"scale\": {\"status\": \"connected\", \"messages\": []}, \"escpos\": {\"status\": \"disconnected\", \"messages\": [\"Printer Not Found\"]}}, \"id\": $jsonid, \"jsonrpc\": \"2.0\"}";
	}
	when (/scale_read/) {
	    # Matamos algun proceso de bascula si queda
	    my @pids = `/bin/ps ax | /bin/grep $dir/scale.pl | /bin/grep -v grep | /usr/bin/awk {'print \$1'}`;
	    my $procesos = @pids;
	    if ($procesos > 0) {
		foreach $pid(@pids) {
		    `kill -9 $pid`;
		}
	    }
	    $peso = `$dir/scale.pl`;
	    #$peso = "0.000" if (!$peso);
	    print $client "Content-type: application/json", Socket::CRLF;
	    print $client Socket::CRLF;
	    @jsonid = split(/\"id\"/, $request{CONTENT});
	    $jsonid = $jsonid[1];
	    $jsonid =~ s/\D//g;
	    print $client "{\"result\": {\"weight\": $peso, \"unit\": \"kg\", \"info\": \"ok\"}, \"id\": $jsonid, \"jsonrpc\": \"2.0\"}";
	}
    }

# Log Request
#        print ("URL: ", $DOCUMENT_ROOT.$request{URL},"\n");
#        foreach (keys(%data)) {
#                print ("$_ = $data{$_}\n"); }
# ----------- Close Connection and loop ------------------

    close $client;
}